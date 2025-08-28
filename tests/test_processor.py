
import pytest
from src.core.audio_processor import separate_stems, transcribe_notes, extract_harmony, detect_bpm
import os

@pytest.fixture(scope="module")
def midi_path():
    path = "output/test/vocals_basic_pitch.mid"
    assert os.path.exists(path)
    return path

def test_extract_harmony(midi_path):
    chords = extract_harmony(midi_path)
    assert isinstance(chords, list)

def test_detect_bpm():
    bpm = detect_bpm("input/test.mp3")
    assert isinstance(bpm, float)

# Testes profissionais e robustos
def test_separate_stems_valid():
    audio_path = "input/test.mp3"
    output_dir = "output/test/test_stems"
    stems = separate_stems(audio_path, output_dir)
    assert isinstance(stems, list)
    assert all(os.path.exists(stem) for stem in stems)

def test_separate_stems_invalid():
    with pytest.raises(FileNotFoundError):
        separate_stems("input/invalido.mp3", "output/test/test_stems")


@pytest.fixture(scope="module")
def valid_stem_path():
    audio_path = "input/test.mp3"
    output_dir = "output/test/test_stems"
    stems = separate_stems(audio_path, output_dir)
    return stems[0]  # vocals.wav

def test_transcribe_notes_valid(valid_stem_path):
    output_dir = "output/test/test_midi"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    midi_file = transcribe_notes(valid_stem_path, output_dir)
    assert os.path.exists(midi_file)

def test_transcribe_notes_invalid():
    with pytest.raises(Exception):
        transcribe_notes("output/test/test_stems/invalido.wav", "output/test/test_midi")

def test_extract_harmony_invalid():
    with pytest.raises(Exception):
        extract_harmony("output/test/invalido.mid")

def test_detect_bpm_invalid():
    with pytest.raises(Exception):
        detect_bpm("input/invalido.mp3")

def test_extract_harmony_content(midi_path):
    chords = extract_harmony(midi_path)
    assert all(isinstance(c, str) for c in chords)
    assert len(chords) > 0