"""Gerador simples de voicings para violão e baixo com heurística de voice-leading.

Implementação leve: não busca exaustivamente todas posições, mas fornece voicings plausíveis
respeitando a afinação e minimizando movimento entre acordes consecutivos.
"""
from typing import List, Dict, Optional, Tuple
import logging
import itertools

logger = logging.getLogger(__name__)

try:
    from music21 import harmony, note as m21_note, interval as m21_interval
except Exception:
    harmony = None
    m21_note = None
    m21_interval = None


DEFAULT_TUNINGS = {
    'guitar': ['E2', 'A2', 'D3', 'G3', 'B3', 'E4'],
    'bass': ['E1', 'A1', 'D2', 'G2']
}


def _chord_to_pitch_names(chord_symbol: str) -> List[Tuple[str, int]]:
    """Retorna lista de (pitchName, octave) a partir de um símbolo de acorde.

    Usa music21 quando disponível. Como fallback constrói uma tríade simples.
    """
    res = []
    try:
        if harmony is not None:
            # sanitize common malformed inputs like "(0.0, 'Cpedal')"
            import re

            cs_input = chord_symbol
            if isinstance(cs_input, str):
                if cs_input.startswith('(') and cs_input.endswith(')'):
                    try:
                        import ast
                        t = ast.literal_eval(cs_input)
                        if isinstance(t, (list, tuple)) and len(t) > 1:
                            cs_input = t[1]
                    except Exception:
                        m = re.search(r"[A-G][#b]?[a-zA-Z0-9_\+\-]*", cs_input)
                        if m:
                            cs_input = m.group(0)
                cs_input = cs_input.strip()

            cs = harmony.ChordSymbol(cs_input)
            for p in getattr(cs, 'pitches', []):
                try:
                    res.append((p.name, p.octave))
                except Exception:
                    res.append((p.name, 4))
            if res:
                return res
    except Exception:
        logger.debug('music21 falhou ao parsear %s', chord_symbol)

    # fallback: extrair token raiz com caracteres válidos
    root = str(chord_symbol).strip().split('/')[0]
    root_name = ''.join([c for c in root if c.isalpha() or c in ['#', 'b']])
    # garantir que o root começa com nota A-G
    if not root_name or root_name[0] not in list('ABCDEFG'):
        return []
    # tríade simples na oitava 3
    return [(root_name, 3), (root_name, 3), (root_name, 3)]


def _find_positions(note_name: str, octave: int, tuning: List[str], max_fret: int = 12):
    """Encontra posições possíveis para uma nota em cada corda.

    Retorna lista de dicts {'string': idx, 'fret': fret, 'note': 'A3'}.
    """
    positions = []
    try:
        if m21_note is None or m21_interval is None:
            return positions
        # sanitize note_name: remove known suffixes like 'pedal', digits after name etc.
        import re
        nn = str(note_name).strip()
        # capture base note (A-G plus optional accidental)
        m = re.match(r"^([A-G][#b]?)[^A-G#b0-9]*", nn)
        if m:
            base = m.group(1)
        else:
            # fallback to first char if possible
            base = nn[0] if nn and nn[0] in 'ABCDEFG' else nn

        note_obj = m21_note.Note(f"{base}{octave}")
        for string_idx, string_note in enumerate(tuning):
            string_note_obj = m21_note.Note(string_note)
            iv = m21_interval.Interval(string_note_obj, note_obj)
            semis = iv.semitones
            if semis is not None and 0 <= semis <= max_fret:
                positions.append({'string': string_idx, 'fret': int(semis), 'note': f"{base}{octave}"})
    except Exception:
        logger.exception('Erro ao calcular posições para %s%s', note_name, octave)
    positions = sorted(positions, key=lambda p: p['fret'])
    return positions


def _generate_candidate_voicings_for_chord(chord_symbol: str, instrument: str = 'guitar', max_fret: int = 12, top_k: int = 20):
    """Gera um conjunto limitado de voicings candidatos para um acorde.

    Cada voicing é um dict mapping string_idx -> fret or None.
    """
    tuning = DEFAULT_TUNINGS.get(instrument, DEFAULT_TUNINGS['guitar'])
    pitches = _chord_to_pitch_names(chord_symbol)
    # para cada pitch, gerar posições
    pitch_positions = [
        _find_positions(name, octv, tuning, max_fret) for name, octv in pitches
    ]
    # remover pitches sem posições
    pitch_positions = [pp for pp in pitch_positions if pp]
    if not pitch_positions:
        # nenhum candidato; retornar voicing mudo
        return [{i: None for i in range(len(tuning))}]

    # construir combinações: para cada pitch escolher uma posição evitando repetição de strings
    candidates = []
    # limitar por combinatória: usar produto mas com corte
    for combo in itertools.product(*pitch_positions):
        strings_map = {i: None for i in range(len(tuning))}
        used = set()
        collision = False
        for pos in combo:
            s = pos['string']
            if s in used:
                collision = True
                break
            used.add(s)
            strings_map[s] = pos['fret']
        if collision:
            continue
        # avaliar custo heurístico: largura das casas e soma de casas
        frets = [f for f in strings_map.values() if f is not None]
        if frets:
            spread = max(frets) - min(frets)
            score = (sum(frets), spread)
        else:
            score = (9999, 9999)
        candidates.append((score, strings_map))
        if len(candidates) > top_k * 5:
            break

    # ordenar e retornar top_k únicos (por mapping)
    candidates_sorted = sorted(candidates, key=lambda x: x[0])
    uniq = []
    seen = set()
    for _, sm in candidates_sorted:
        key = tuple((sm[i] if sm[i] is not None else -1) for i in range(len(tuning)))
        if key in seen:
            continue
        seen.add(key)
        uniq.append(sm)
        if len(uniq) >= top_k:
            break
    return uniq


def _cost_between_voicings(v1: Dict[int, Optional[int]], v2: Dict[int, Optional[int]]) -> int:
    """Custo heurístico entre dois voicings: soma das diferenças absolutas das casas.

    'x' / None tratado como penalidade alta quando trocando para/de uma nota.
    """
    cost = 0
    for s in sorted(v1.keys()):
        f1 = v1.get(s)
        f2 = v2.get(s)
        if f1 is None and f2 is None:
            continue
        if f1 is None or f2 is None:
            cost += 6  # penalidade fixa para mudança de/para corda não tocada
        else:
            cost += abs(int(f1) - int(f2))
    return cost


def generate_voicings(chord_sequence: List[str], instrument: str = 'guitar', max_fret: int = 12) -> List[Dict]:
    """Gera uma sequência de voicings para os acordes dados aplicando heurística de voice-leading.

    Usa programação dinâmica para selecionar voicings candidatos que minimizam o movimento total.
    """
    if not chord_sequence:
        return []
    tuning = DEFAULT_TUNINGS.get(instrument, DEFAULT_TUNINGS['guitar'])
    from src.core.chord_forms import ChordFormsGenerator
    gen = ChordFormsGenerator()

    # gerar candidatos por acorde
    all_candidates = [
        _generate_candidate_voicings_for_chord(sym, instrument, max_fret) for sym in chord_sequence
    ]

    # dinâmica: cada estado é índice do acorde e index do candidato
    dp = []  # list of dict: idx -> (cost, prev_idx)
    dp.append({i: (0, None) for i in range(len(all_candidates[0]))})

    # inicial costs: zero
    for idx in range(1, len(all_candidates)):
        dp.append({})
        for j, cand_j in enumerate(all_candidates[idx]):
            best_cost = None
            best_prev = None
            for i, cand_i in enumerate(all_candidates[idx - 1]):
                prev_cost = dp[idx - 1].get(i, (999999, None))[0]
                cost = prev_cost + _cost_between_voicings(cand_i, cand_j)
                if best_cost is None or cost < best_cost:
                    best_cost = cost
                    best_prev = i
            dp[idx][j] = (best_cost if best_cost is not None else 999999, best_prev)

    # reconstruir caminho ótimo
    last = len(all_candidates) - 1
    # encontrar melhor índice final
    best_final = min(dp[last].items(), key=lambda x: x[1][0])[0]
    seq_idx = best_final
    chosen = [None] * len(all_candidates)
    for k in range(last, -1, -1):
        chosen[k] = all_candidates[k][seq_idx]
        seq_idx = dp[k][seq_idx][1] if dp[k][seq_idx][1] is not None else 0

    out = []
    for sym, voicing in zip(chord_sequence, chosen):
        try:
            display = {s: (('x' if voicing[s] is None else int(voicing[s]))) for s in voicing}
            if instrument == 'guitar':
                svals = []
                for i in range(6):
                    v = display.get(i, 'x')
                    svals.append(str(v))
                chord_form = ''.join(svals)
            else:
                chord_form = sym
            diagram = gen.generate_chord_diagram(chord_form, instrument)
            out.append({'symbol': sym, 'strings': display, 'diagram': diagram})
        except Exception:
            logger.exception('Erro gerando voicing para %s', sym)
            out.append({'symbol': sym, 'strings': {}, 'diagram': 'erro'})
    return out
