import streamlit as st
import pytest
from src.core.audio_processor import separate_stems, transcribe_notes, extract_harmony, detect_bpm, analyze_melody
import os

# Teste de integração da UI (simulação)
def test_ui_audio_flow(tmp_path):
    # Simula upload e processamento
    audio_path = "input/test.mp3"
    output_dir = tmp_path / "output"
    stems = separate_stems(audio_path, str(output_dir))
    assert len(stems) == 2
    vocal_midi = transcribe_notes(stems[0], str(output_dir))
    chords = extract_harmony(vocal_midi)
    bpm = detect_bpm(audio_path)
    melody_info = analyze_melody(vocal_midi)
    assert isinstance(chords, list)
    assert isinstance(bpm, float)
    assert isinstance(melody_info, dict)
    assert "key" in melody_info

# Teste de upload inválido na UI
def test_ui_invalid_upload():
    with pytest.raises(Exception):
        separate_stems("input/invalido.mp3", "output/test")
