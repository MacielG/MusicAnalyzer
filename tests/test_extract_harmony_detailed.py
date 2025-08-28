import tempfile
import os
import pytest


music21 = pytest.importorskip('music21')

from src.core.audio_processor import extract_harmony_detailed


def test_extract_csharp7_from_midi(tmp_path):
    # cria um stream com um ChordSymbol C#7 e escreve para MIDI
    from music21 import stream, harmony, chord

    s = stream.Stream()
    cs = harmony.ChordSymbol('C#7')
    # obter pitches e construir acorde
    try:
        pitches = cs.pitches
    except Exception:
        # fallback: construir manualmente (C# E# G# B)
        pitches = ['C#4', 'E#4', 'G#4', 'B3']
    ch = chord.Chord(pitches)
    ch.quarterLength = 4.0
    s.append(ch)

    midi_path = tmp_path / 'csharp7.mid'
    s.write('midi', fp=str(midi_path))

    events = extract_harmony_detailed(str(midi_path))
    # Deve encontrar pelo menos um evento com símbolo contendo 'C#' ou 'C#7'
    symbols = [e.get('symbol', '') for e in events]
    assert any(('C#' in s or 'C#7' in s or 'Db' in s) for s in symbols), f"Símbolos detectados: {symbols}"
