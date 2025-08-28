import pytest
from src.core.chord_forms import ChordFormsGenerator


def test_generate_common_and_dynamic():
    g = ChordFormsGenerator()
    forms = g.generate_chord_forms('C', 'guitar')
    assert isinstance(forms, list) and len(forms) > 0


def test_generate_guitar_diagram_variants():
    g = ChordFormsGenerator()
    variants = ['x32010', '320003', '022100', 'x02220']
    for v in variants:
        d = g.generate_chord_diagram(v, 'guitar')
        assert isinstance(d, str)
        lines = d.splitlines()
        # O diagrama deve ter 6 linhas (e, B, G, D, A, E)
        assert len(lines) == 6
        assert all('|' in line for line in lines)
