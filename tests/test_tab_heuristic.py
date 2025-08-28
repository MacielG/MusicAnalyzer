from music21 import note
from src.core.audio_processor import format_tab_line, find_positions_on_neck


def make_note(name):
    return note.Note(name)


def test_find_positions_on_neck_basic():
    tuning = ["E2", "A2", "D3", "G3", "B3", "E4"]
    pos = find_positions_on_neck('C', 4, tuning)
    assert isinstance(pos, list)
    # Deve conter alguma posição para C4
    assert any(p['note'] == 'C4' for p in pos)


def test_format_tab_line_avoid_collisions():
    # notas: C4 and E4 and G4 (C major), várias posições possíveis
    n1 = make_note('C4')
    n2 = make_note('E4')
    n3 = make_note('G4')
    line = format_tab_line([n1, n2, n3], 'guitar')
    # deve produzir 6 linhas invertidas em string única com '-' e números
    assert isinstance(line, str)
    parts = line.split('-')
    assert len(parts) == 6
    # pelo menos uma casa numérica deve aparecer (não todas '-')
    assert any(p.isdigit() for p in parts)
