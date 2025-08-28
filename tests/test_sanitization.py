import ast
import re
from src.core.audio_processor import resolve_chord_progression


def test_extract_chord_symbol_from_stringified_tuple():
    inp = {"vocals": ["(0.0, 'Cpedal')", "(1.0, 'Dmaj7')"]}
    res = resolve_chord_progression(inp)
    # We expect that sanitization extracts C and Dmaj7 (pedal removed)
    assert 'C' in res or 'Cpedal' not in ' '.join(res)
    assert any('D' in s or 'Dmaj7' in s for s in res)


def test_resolve_chord_progression_with_simple_strings():
    inp = {"vocals": ["C", "G", "Am"]}
    res = resolve_chord_progression(inp)
    assert res == ['C', 'G', 'Am']
