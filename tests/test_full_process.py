def test_invalid_file(tmp_path):
    # Testa arquivo corrompido
    invalid_path = tmp_path / "invalid.mp3"
    invalid_path.write_bytes(b"not a real mp3")
    stems_dir = tmp_path / "invalid_test_stems"
    stems_dir.mkdir()
    import pytest
    with pytest.raises(Exception):
        separate_stems(str(invalid_path), str(stems_dir))

def test_unsupported_format(tmp_path):
    # Testa formato não suportado
    unsupported_path = tmp_path / "test.txt"
    unsupported_path.write_text("texto")
    stems_dir = tmp_path / "unsupported_test_stems"
    stems_dir.mkdir()
    import pytest
    with pytest.raises(Exception):
        separate_stems(str(unsupported_path), str(stems_dir))

def test_chunk_sizes():
    mp3_path = "input/Marina Sena - Ouro de Tolo (Clipe Oficial).mp3"
    for chunk_size in [10, 30, 60]:
        stems_dir = f"output/chunk_test_{chunk_size}/stems"
        midi_dir = f"output/chunk_test_{chunk_size}/midi"
        os.makedirs(stems_dir, exist_ok=True)
        os.makedirs(midi_dir, exist_ok=True)
        stems = separate_stems(mp3_path, stems_dir, eco_mode=True, chunk_size=chunk_size)
        assert len(stems) >= 2
        vocals_path = [s for s in stems if "vocals" in s or "vocals_eco" in s][0]
        midi_file = transcribe_notes(vocals_path, midi_dir, eco_mode=True, chunk_size=chunk_size)
        assert isinstance(midi_file, list)
        for mf in midi_file:
            assert os.path.exists(mf)

def test_all_instruments():
    mp3_path = "input/Marina Sena - Ouro de Tolo (Clipe Oficial).mp3"
    stems_dir = "output/instr_test/stems"
    midi_dir = "output/instr_test/midi"
    os.makedirs(stems_dir, exist_ok=True)
    os.makedirs(midi_dir, exist_ok=True)
    stems = separate_stems(mp3_path, stems_dir)
    vocals_path = [s for s in stems if "vocals" in s][0]
    midi_file = transcribe_notes(vocals_path, midi_dir)
    for instr in ["guitar", "bass", "ukulele"]:
        tab = generate_tab(midi_file, instrument=instr)
        assert isinstance(tab, str)
        assert "Não foi possível" not in tab

def test_missing_stem():
    # Testa caso de stem ausente
    midi_dir = "output/missing_stem/midi"
    os.makedirs(midi_dir, exist_ok=True)
    import pytest
    with pytest.raises(Exception):
        extract_harmony("input/nonexistent.mid")

def test_simulated_eco_mode():
    # Simula eco mode forçado
    mp3_path = "input/Marina Sena - Ouro de Tolo (Clipe Oficial).mp3"
    stems_dir = "output/sim_eco/stems"
    midi_dir = "output/sim_eco/midi"
    os.makedirs(stems_dir, exist_ok=True)
    os.makedirs(midi_dir, exist_ok=True)
    stems = separate_stems(mp3_path, stems_dir, eco_mode=True, chunk_size=15)
    vocals_path = [s for s in stems if "vocals" in s or "vocals_eco" in s][0]
    midi_file = transcribe_notes(vocals_path, midi_dir, eco_mode=True, chunk_size=15)
    chords = extract_harmony(midi_file, eco_mode=True)
    tab = generate_tab(midi_file, eco_mode=True)
    melody = analyze_melody(midi_file, eco_mode=True)
    assert isinstance(chords, list)
    assert isinstance(tab, str)
    assert isinstance(melody, dict)
import os
import pytest
from src.core.audio_processor import separate_stems, transcribe_notes, extract_harmony, generate_tab, analyze_melody


def test_full_process_marina_sena():
    mp3_path = "input/Marina Sena - Ouro de Tolo (Clipe Oficial).mp3"
    stems_dir = "output/full_test/stems"
    midi_dir = "output/full_test/midi"
    tab_dir = "output/full_test/tab"
    melody_dir = "output/full_test/melody"

    # Garantir diretórios
    os.makedirs(stems_dir, exist_ok=True)
    os.makedirs(midi_dir, exist_ok=True)
    os.makedirs(tab_dir, exist_ok=True)
    os.makedirs(melody_dir, exist_ok=True)

    # Teste normal
    stems = separate_stems(mp3_path, stems_dir)
    assert len(stems) >= 2
    vocals_path = [s for s in stems if "vocals" in s][0]
    assert os.path.exists(vocals_path)

    midi_file = transcribe_notes(vocals_path, midi_dir)
    if isinstance(midi_file, list):
        for mf in midi_file:
            assert os.path.exists(mf)
    else:
        assert os.path.exists(midi_file)

    chords = extract_harmony(midi_file)
    assert isinstance(chords, list)
    assert len(chords) > 0

    tab = generate_tab(midi_file)
    assert isinstance(tab, str)
    assert "Não foi possível" not in tab

    melody = analyze_melody(midi_file)
    assert isinstance(melody, dict)
    assert melody.get("note_count", 0) > 0

    with open(os.path.join(tab_dir, "tab.txt"), "w") as f:
        f.write(tab)
    with open(os.path.join(melody_dir, "melody.txt"), "w") as f:
        f.write(str(melody))
    with open(os.path.join(midi_dir, "chords.txt"), "w") as f:
        f.write(str(chords))

    assert os.path.exists(os.path.join(tab_dir, "tab.txt"))
    assert os.path.exists(os.path.join(melody_dir, "melody.txt"))
    assert os.path.exists(os.path.join(midi_dir, "chords.txt"))

def test_full_process_marina_sena_eco():
    mp3_path = "input/Marina Sena - Ouro de Tolo (Clipe Oficial).mp3"
    stems_dir = "output/full_test_eco/stems"
    midi_dir = "output/full_test_eco/midi"
    tab_dir = "output/full_test_eco/tab"
    melody_dir = "output/full_test_eco/melody"

    os.makedirs(stems_dir, exist_ok=True)
    os.makedirs(midi_dir, exist_ok=True)
    os.makedirs(tab_dir, exist_ok=True)
    os.makedirs(melody_dir, exist_ok=True)

    stems = separate_stems(mp3_path, stems_dir, eco_mode=True, chunk_size=30)
    assert len(stems) >= 2
    vocals_path = [s for s in stems if "vocals" in s or "vocals_eco" in s][0]
    assert os.path.exists(vocals_path)

    midi_file = transcribe_notes(vocals_path, midi_dir, eco_mode=True, chunk_size=30)
    assert isinstance(midi_file, list)
    for mf in midi_file:
        assert os.path.exists(mf)

    chords = extract_harmony(midi_file, eco_mode=True)
    assert isinstance(chords, list)
    assert len(chords) > 0

    tab = generate_tab(midi_file, eco_mode=True)
    assert isinstance(tab, str)
    assert "Não foi possível" not in tab

    melody = analyze_melody(midi_file, eco_mode=True)
    assert isinstance(melody, dict)
    assert melody.get("note_count", 0) > 0

    with open(os.path.join(tab_dir, "tab.txt"), "w") as f:
        f.write(tab)
    with open(os.path.join(melody_dir, "melody.txt"), "w") as f:
        f.write(str(melody))
    with open(os.path.join(midi_dir, "chords.txt"), "w") as f:
        f.write(str(chords))

    assert os.path.exists(os.path.join(tab_dir, "tab.txt"))
    assert os.path.exists(os.path.join(melody_dir, "melody.txt"))
    assert os.path.exists(os.path.join(midi_dir, "chords.txt"))
