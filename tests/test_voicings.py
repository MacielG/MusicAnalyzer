import os
from src.core.voicings import generate_voicings


def test_generate_voicings_basic_sequence():
    seq = ['C', 'G', 'Am', 'F']
    vs = generate_voicings(seq, instrument='guitar')
    assert isinstance(vs, list)
    assert len(vs) == len(seq)
    for v in vs:
        assert 'symbol' in v
        assert 'strings' in v
        assert 'diagram' in v
        # garantir que strings seja um dict com 6 chaves para guitarra
        assert isinstance(v['strings'], dict)
        assert len(v['strings']) == 6


def test_voicings_frets_within_range():
    seq = ['E', 'A']
    vs = generate_voicings(seq, instrument='guitar')
    for v in vs:
        for s, fret in v['strings'].items():
            if fret != 'x':
                assert isinstance(fret, int)
                assert 0 <= fret <= 12
