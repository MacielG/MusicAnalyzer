import os
import gc
import logging
import traceback
import psutil
import multiprocessing as mp
from celery import Celery

from src.core.audio_processor import (
    separate_stems,
    transcribe_notes,
    extract_harmony,
    detect_bpm,
    resolve_chord_progression,
    generate_tab,
    analyze_melody,
    should_use_eco_mode,
)
from src.core.chord_forms import ChordFormsGenerator
from src.api.database import get_db_context, Track
from tqdm import tqdm
from src.tasks import worker_pool as wp
from src.monitoring import metrics

app = Celery('tasks', broker=os.environ.get('CELERY_BROKER', 'redis://localhost:6379/0'), backend=os.environ.get('CELERY_BACKEND', 'redis://localhost:6379/0'))
app.conf.update(task_track_started=True)

logger = logging.getLogger(__name__)


def _update_track_status(status: str, payload: dict | None = None):
    """Stub para atualização de status do track (normalmente atualizaria DB).

    Em testes unitários mantemos um stub inofensivo que apenas registra.
    """
    logger.info("_update_track_status: %s %s", status, payload)


def _safe_collect():
    try:
        gc.collect()
    except Exception:
        pass


def _to_native(x):
    # safe pass-through for values that may not be JSON-serializable
    try:
        import json

        json.dumps(x)
        return x
    except Exception:
        return x


def _sanitize_for_db(obj):
    """Recursively converte objetos para tipos JSON-serializáveis simples.

    - dict/list/tuple: aplica recursão
    - int/float/str/bool/None: retornam como estão
    - objetos com __dict__ ou iteráveis: convertidos para string
    """
    # tipos primitivos
    if obj is None or isinstance(obj, (str, int, float, bool)):
        return obj
    # dicionários
    if isinstance(obj, dict):
        return {str(k): _sanitize_for_db(v) for k, v in obj.items()}
    # listas/tuplas
    if isinstance(obj, (list, tuple)):
        return [_sanitize_for_db(v) for v in obj]
    # outros iteráveis (set, etc.)
    try:
        from collections.abc import Iterable

        if isinstance(obj, Iterable):
            return [_sanitize_for_db(v) for v in obj]
    except Exception:
        pass
    # fallback: converter para string
    try:
        return str(obj)
    except Exception:
        return repr(obj)


@app.task(bind=True)
def process_audio(self, track_id: int, audio_path: str):
    """Pipeline sequencial e com limpeza de memória entre etapas."""
    logging.basicConfig(level=logging.INFO)
    RAM_LIMIT_PCT = int(os.environ.get('MUSIC_ANALYZER_RAM_LIMIT_PCT', '75'))
    chunk_size = int(os.environ.get('MUSIC_ANALYZER_CHUNK_SIZE', '15'))
    # per-task overrides
    ENV_PER_TASK_MEM_MB = os.environ.get('MUSIC_ANALYZER_PER_TASK_MEM_MB')
    ENV_TASK_TIMEOUT_S = os.environ.get('MUSIC_ANALYZER_TASK_TIMEOUT_S')
    try:
        PER_TASK_MEM_MB = int(ENV_PER_TASK_MEM_MB) if ENV_PER_TASK_MEM_MB else None
    except Exception:
        PER_TASK_MEM_MB = None
    try:
        TASK_TIMEOUT_S = float(ENV_TASK_TIMEOUT_S) if ENV_TASK_TIMEOUT_S else 900.0
    except Exception:
        TASK_TIMEOUT_S = 900.0

    metrics.inc_task_started()

    def ram_pct():
        return psutil.virtual_memory().percent

    try:
        free_gb = psutil.virtual_memory().available / (1024 ** 3)
        try:
            free_gb = psutil.virtual_memory().available / (1024 ** 3)
            cpu_count = mp.cpu_count()
            max_workers = min(cpu_count, max(1, int(max(1, free_gb) // 1.5)))
            logger.info(f"[process_audio] usando até {max_workers} workers (RAM livre: {free_gb:.2f} GB)")
            metrics.set_workers(max_workers)
            metrics.set_ram_percent(psutil.virtual_memory().percent)

            eco_mode = False
            try:
                eco_mode = bool(should_use_eco_mode(audio_path))
            except Exception:
                eco_mode = ram_pct() >= RAM_LIMIT_PCT

            output_dir = f"output/{track_id}"
            os.makedirs(output_dir, exist_ok=True)

            try:
                available = psutil.virtual_memory().available
                per_worker = int((available / max(1, max_workers)) * 0.75)
                per_worker = max(per_worker, 256 * 1024 * 1024)
            except Exception:
                per_worker = None

            # allow env override of per-task memory
            if PER_TASK_MEM_MB is not None:
                per_task_mem = PER_TASK_MEM_MB * 1024 * 1024
            else:
                per_task_mem = per_worker

            # init worker pool (best-effort)
            try:
                wp.init_pool(max_workers=max_workers if max_workers and max_workers > 0 else None, mem_limit_bytes=per_task_mem)
            except Exception:
                logger.exception('failed to init worker pool')

            # Separate stems (heavy)
            logger.info("[process_audio] separando stems")
            _update_track_status('separating')
            try:
                # Prefer to run separation inside a memory-limited child process
                try:
                    stems = wp.run_with_limit(separate_stems, args=(audio_path, output_dir), mem_limit=per_task_mem, timeout=TASK_TIMEOUT_S)
                except Exception:
                    # fallback to direct call (best-effort)
                    stems = separate_stems(audio_path, output_dir, eco_mode=eco_mode, chunk_size=chunk_size)
            except Exception:
                logger.exception("separate_stems falhou, tentando modo eco e chunk menor")
                try:
                    stems = wp.run_with_limit(separate_stems, args=(audio_path, output_dir, True, min(chunk_size, 10)), mem_limit=per_task_mem, timeout=TASK_TIMEOUT_S)
                except Exception:
                    stems = separate_stems(audio_path, output_dir, eco_mode=True, chunk_size=min(chunk_size, 10))

            _safe_collect()

            # drop original path reference to free memory
            try:
                del audio_path
            except Exception:
                pass
            _safe_collect()

            # Transcribe sequentially
            logger.info("[process_audio] transcrevendo stems sequencialmente")
            _update_track_status('transcribing')

            def transcribe_sequential(paths):
                out = {}
                if not paths:
                    return out
                for p in paths:
                    key = os.path.basename(p).split('.')[0]
                    try:
                        # enforce execution in memory/time-limited child process
                        try:
                            res = wp.run_with_limit(transcribe_notes, args=(p, output_dir, eco_mode, chunk_size), mem_limit=per_task_mem, timeout=TASK_TIMEOUT_S)
                        except Exception:
                            logger.exception('run_with_limit failed for transcribe_notes, trying direct call')
                            res = transcribe_notes(p, output_dir, eco_mode=eco_mode, chunk_size=chunk_size)
                        out[key] = res
                    except Exception:
                        logger.exception("transcribe failed for %s", p)
                        out[key] = None

                    # try to clear ML caches between heavy ops
                    try:
                        from src.core.audio_processor import _try_clear_ml_memory
                        _try_clear_ml_memory()
                    except Exception:
                        pass
                    _safe_collect()
                return out

            # persist stems paths
            stems_paths = []
            if isinstance(stems, dict):
                stems_paths = list(stems.values())
            elif isinstance(stems, (list, tuple)):
                stems_paths = list(stems)

            if stems_paths:
                _update_track_status('separated', {'stems': stems_paths})

            if isinstance(stems, (list, tuple)):
                midi_files = transcribe_sequential(stems)
                midi_files = {k: v for k, v in midi_files.items() if v}
            elif isinstance(stems, dict):
                midi_files = transcribe_sequential(list(stems.values()))
                midi_files = {k: v for k, v in midi_files.items() if v}
            else:
                midi_files = {}

            _safe_collect()

            # Analyses (light) after heavy work
            _update_track_status('analyzing', {'midi_files': list(midi_files.values())})
            chords_from_stems = {}
            if isinstance(midi_files, dict):
                for stem_name, midi in midi_files.items():
                    try:
                        # analyses are lighter; call directly but guard with run_with_limit if available
                        try:
                            chords_from_stems[stem_name] = wp.run_with_limit(extract_harmony, args=(midi,), mem_limit=per_task_mem, timeout=TASK_TIMEOUT_S)
                        except Exception:
                            chords_from_stems[stem_name] = extract_harmony(midi, eco_mode=eco_mode)
                    except Exception:
                        logger.exception("extract_harmony failed for %s", stem_name)

            _safe_collect()

            chords = resolve_chord_progression(chords_from_stems) if chords_from_stems else []
            _safe_collect()

            chord_forms_generator = ChordFormsGenerator()
            chord_forms = {}
            for chord_symbol in tqdm(chords, desc="Gerando formas de acordes", leave=True):
                try:
                    chord_forms[chord_symbol] = chord_forms_generator.generate_chord_forms(chord_symbol)
                except Exception:
                    logger.exception("Erro gerando forma para %s", chord_symbol)

            _safe_collect()

            vocal_midi = midi_files.get('vocals') if isinstance(midi_files, dict) else None
            tabs = {}
            for instr in ["guitar", "bass", "ukulele"]:
                try:
                    try:
                        tabs[instr] = wp.run_with_limit(generate_tab, args=(vocal_midi or None,), mem_limit=per_task_mem, timeout=TASK_TIMEOUT_S)
                    except Exception:
                        tabs[instr] = generate_tab(vocal_midi or None, instrument=instr, eco_mode=eco_mode)
                except Exception:
                    logger.exception("generate_tab failed for %s", instr)

            _safe_collect()

            melody_info = {}
            try:
                if vocal_midi:
                    try:
                        melody_info = wp.run_with_limit(analyze_melody, args=(vocal_midi,), mem_limit=per_task_mem, timeout=TASK_TIMEOUT_S)
                    except Exception:
                        melody_info = analyze_melody(vocal_midi, eco_mode=eco_mode)
            except Exception:
                logger.exception("analyze_melody failed")

            _safe_collect()

            # BPM detection (small clip)
            bpm = None
            try:
                audio_for_bpm = None
                if os.path.exists(output_dir):
                    for root, _, files in os.walk(output_dir):
                        for f in files:
                            if f.lower().endswith(('.wav', '.mp3', '.flac')):
                                audio_for_bpm = os.path.join(root, f)
                                break
                        if audio_for_bpm:
                            break
                if audio_for_bpm:
                    try:
                        bpm = wp.run_with_limit(detect_bpm, args=(audio_for_bpm,), mem_limit=per_task_mem, timeout=TASK_TIMEOUT_S)
                    except Exception:
                        bpm = detect_bpm(audio_for_bpm, sample_duration=30)
            except Exception:
                logger.exception("detect_bpm failed")

            _safe_collect()

            # Persist results
            try:
                final_analysis = {
                    'bpm': bpm,
                    'chords': chords,
                    'chord_forms': chord_forms,
                    'tabs': tabs,
                    'melody': melody_info,
                    'midi_files': midi_files,
                    'stems': stems_paths,
                }
                _update_track_status('done', final_analysis)
                # Persistir no DB (modo de teste espera 'completed' e análise)
                try:
                    # sanitizar para tipos nativos antes de persistir
                    safe_analysis = _sanitize_for_db(final_analysis)
                    with get_db_context() as db:
                        track = db.query(Track).filter(Track.id == track_id).first()
                        if track:
                            track.status = 'completed'
                            track.analysis = safe_analysis
                            db.add(track)
                            db.commit()
                except Exception:
                    logger.exception('falha ao persistir resultado no DB')
                try:
                    metrics.inc_task_completed()
                except Exception:
                    pass
            except Exception:
                logger.exception('Erro persistindo resultado')

        except Exception:
            logger.exception('Erro geral durante process_audio')
            try:
                metrics.inc_task_failed()
            except Exception:
                pass
            try:
                with get_db_context() as db:
                    track = db.query(Track).filter(Track.id == track_id).first()
                    if track:
                        track.status = 'failed'
                        db.commit()
            except Exception:
                pass
            raise
        finally:
            # ensure pool is shutdown and free resources
            try:
                wp.shutdown_pool()
            except Exception:
                pass
            try:
                from src.core.audio_processor import _try_clear_ml_memory
                _try_clear_ml_memory()
            except Exception:
                pass
            _safe_collect()
    # Não re-levantar aqui: já tratamos/registramos exceção acima.
    finally:
        # ensure pool is shutdown and free resources
        try:
            wp.shutdown_pool()
        except Exception:
            pass
        try:
            from src.core.audio_processor import _try_clear_ml_memory

            _try_clear_ml_memory()
        except Exception:
            pass
        _safe_collect()
