import pytest
from src.core.chord_forms import ChordFormsGenerator

def test_generate_chord_diagram_guitar():
    gen = ChordFormsGenerator()
    diagram = gen.generate_chord_diagram("x32010", "guitar")
    assert isinstance(diagram, str)
    assert "e |" in diagram or "Forma dinâmica" in diagram

def test_generate_chord_diagram_ukulele():
    gen = ChordFormsGenerator()
    diagram = gen.generate_chord_diagram("0003", "ukulele")
    assert isinstance(diagram, str)
    assert "A |" in diagram or "Forma dinâmica" in diagram

def test_generate_chord_diagram_piano():
    gen = ChordFormsGenerator()
    diagram = gen.generate_chord_diagram("C4-E4-G4", "piano")
    assert isinstance(diagram, str)
    assert "C4-E4-G4" in diagram or "Forma dinâmica" in diagram
