import pytest
from src.core.audio_processor import resolve_chord_progression, format_tab_line, find_positions_on_neck, identify_phrases
from music21 import note

def test_resolve_chord_progression():
    chords = {
        "vocals": ["C", "G"],
        "accompaniment": ["Am", "F"]
    }
    result = resolve_chord_progression(chords)
    assert set(result) == set(["C", "G", "Am", "F"])


def test_format_tab_line_guitar():
    n = note.Note("C4")
    line = format_tab_line([n], "guitar")
    assert isinstance(line, str)
    assert "-" in line


def test_find_positions_on_neck():
    positions = find_positions_on_neck("C", 4, ["E2", "A2", "D3", "G3", "B3", "E4"])
    assert isinstance(positions, list)
    assert all("string" in p and "fret" in p for p in positions)


def test_identify_phrases():
    n1 = note.Note("C4"); n1.offset = 0; n1.duration.quarterLength = 1
    n2 = note.Note("D4"); n2.offset = 2; n2.duration.quarterLength = 1
    melody = [n1, n2]
    phrases = identify_phrases(melody, rest_threshold=0.5)
    assert isinstance(phrases, list)
    assert len(phrases) == 2
