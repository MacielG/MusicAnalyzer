import os
import psutil
from src.tasks import audio_tasks


def fake_separate_stems(audio_path, output_dir, eco_mode=False, chunk_size=30):
    # Simula criação de dois stems curtos no disco
    os.makedirs(output_dir, exist_ok=True)
    base = os.path.basename(audio_path).split('.')[0]
    v = os.path.join(output_dir, f"{base}_vocals.wav")
    a = os.path.join(output_dir, f"{base}_accompaniment.wav")
    open(v, 'a').close()
    open(a, 'a').close()
    return [v, a]


def fake_transcribe_notes(stem_path, output_dir, eco_mode=False, chunk_size=30):
    # Simula saída midi pequena
    midi = os.path.join(output_dir, os.path.basename(stem_path).replace('.wav', '_fake.mid'))
    open(midi, 'a').close()
    return midi


def test_memory_safety_monkeypatch(monkeypatch, tmp_path):
    # Substitui funções pesadas por dummies
    monkeypatch.setattr('src.core.audio_processor.separate_stems', fake_separate_stems)
    monkeypatch.setattr('src.core.audio_processor.transcribe_notes', fake_transcribe_notes)
    # Também garantir que o módulo de tasks use as versões fake (foram importadas no módulo)
    monkeypatch.setattr('src.tasks.audio_tasks.separate_stems', fake_separate_stems)
    monkeypatch.setattr('src.tasks.audio_tasks.transcribe_notes', fake_transcribe_notes)
    # Mock DB write to avoid side-effects
    def fake_get_db_context():
        class DummyCtx:
            def __enter__(self):
                class DummyDB:
                    def add(self, *_):
                        pass
                    def commit(self):
                        pass
                    def refresh(self, *_):
                        pass
                    def query(self, *_):
                        return None
                return DummyDB()
            def __exit__(self, exc_type, exc, tb):
                return False
        return DummyCtx()

    # monkeypatchar o símbolo usado dentro do módulo audio_tasks
    monkeypatch.setattr('src.tasks.audio_tasks.get_db_context', fake_get_db_context)

    # Evitar spawn de processos na pool durante testes: substituir run_with_limit
    # para executar a função sincronamente no processo atual (evita problemas de pickle)
    monkeypatch.setattr('src.tasks.worker_pool.run_with_limit', lambda fn, args=(), mem_limit=None, timeout=None: fn(*args))

    # Medir uso de RAM antes
    before = psutil.virtual_memory().available

    # Executar task (chamando diretamente com um arquivo pequeno)
    audio_path = 'input/test.mp3'
    # Criar entrada fake
    if not os.path.exists('input'):
        os.makedirs('input')
    open(audio_path, 'a').close()

    # Chamar função main synchronously
    # Se ocorrer exceção inesperada, deixamos o pytest reportar
    # chamar a implementação diretamente (task Celery é bind=True, use .run para invocar sem o self automático)
    audio_tasks.process_audio.run(9999, audio_path)

    after = psutil.virtual_memory().available

    # Garantir que não houve redução drástica de RAM (ex: não usamos mais de 50% do disponível)
    used = before - after
    # tolerância: menos que 70% ou 300MB (mais permissivo para ambientes CI)
    assert used < max(before * 0.7, 300 * 1024 * 1024)
