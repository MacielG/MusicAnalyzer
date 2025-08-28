from pathlib import Path
from music21 import stream, note, midi
from src.core.audio_processor import extract_harmony


def _write_test_midi(path: Path):
    s = stream.Stream()
    s.append(note.Note('C4', quarterLength=1.0))
    s.append(note.Note('G4', quarterLength=1.0))
    mf = midi.translate.streamToMidiFile(s)
    mf.open(str(path), 'wb')
    mf.write()
    mf.close()


def test_extract_harmony_eco(tmp_path):
    p = tmp_path / 'test.mid'
    _write_test_midi(p)
    res = extract_harmony(str(p), eco_mode=True)
    # expected to get at least one tuple (offset, symbol)
    assert isinstance(res, list)
    assert len(res) >= 1
    # symbols should be strings
    assert all(isinstance(s, tuple) for s in res)
    assert all(isinstance(s[1], str) for s in res)
