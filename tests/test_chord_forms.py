import pytest
from src.core.chord_forms import ChordFormsGenerator

def test_generate_chord_forms_guitar():
    gen = ChordFormsGenerator()
    forms = gen.generate_chord_forms("C", "guitar")
    assert isinstance(forms, list)
    assert any("x32010" in f for f in forms)

def test_generate_chord_forms_piano():
    gen = ChordFormsGenerator()
    forms = gen.generate_chord_forms("C", "piano")
    assert isinstance(forms, list)
    assert any("C4-E4-G4" in f for f in forms)

def test_generate_chord_forms_ukulele():
    gen = ChordFormsGenerator()
    forms = gen.generate_chord_forms("C", "ukulele")
    assert isinstance(forms, list)
    assert any("0003" in f for f in forms)

def test_generate_chord_forms_dynamic():
    gen = ChordFormsGenerator()
    forms = gen.generate_chord_forms("Am", "guitar")
    assert isinstance(forms, list)
    assert any("Forma dinâmica" in f or "Forma não disponível" in f for f in forms)
