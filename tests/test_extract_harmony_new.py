import tempfile
import os
from music21 import stream, chord, note, midi
from src.core.audio_processor import extract_harmony


def test_extract_harmony_simple_chords():
    s = stream.Stream()
    # C major at 0.0
    s.append(chord.Chord(['C4','E4','G4']))
    # G major at offset 1.0
    s.append(chord.Chord(['G3','B3','D4']))
    # F major at offset 2.0
    s.insert(2.0, chord.Chord(['F3','A3','C4']))

    tmp = tempfile.NamedTemporaryFile(delete=False, suffix='.mid')
    tmp_name = tmp.name
    tmp.close()
    mf = midi.translate.streamToMidiFile(s)
    mf.open(tmp_name, 'wb')
    mf.write()
    mf.close()

    try:
        res = extract_harmony(tmp_name, eco_mode=False)
        # Espera-se lista de tuplas (offset, symbol)
        assert isinstance(res, list)
        assert all(isinstance(t, tuple) and len(t) >= 2 for t in res)
        offsets = [t[0] for t in res]
        symbols = [t[1] for t in res]
        assert 0.0 in offsets
        assert any('G' in s for s in symbols)
    finally:
        # cleanup; se falhar, deve-se registrar erro em vez de silenciar
        if os.path.exists(tmp_name):
            os.remove(tmp_name)
