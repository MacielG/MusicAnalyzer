import os
import pytest


pytestmark = pytest.mark.skipif(
    os.environ.get('RUN_INTEGRATION', 'false').lower() not in ('1', 'true', 'yes'),
    reason='Integration tests are skipped by default; set RUN_INTEGRATION=1 to run'
)


def test_pipeline_smoke(tmp_path):
    # Smoke test placeholder: requires ffmpeg, spleeter and basic_pitch models available in the environment.
    # This test will be executed only when RUN_INTEGRATION=1 is set by the user/CI.
    from src.core.audio_processor import separate_stems, transcribe_notes, extract_harmony
    sample = 'input/test.mp3'
    assert os.path.exists(sample), 'Sample file expected at input/test.mp3 for integration smoke'
    out = tmp_path / 'out'
    os.makedirs(out, exist_ok=True)
    stems = separate_stems(sample, str(out))
    assert isinstance(stems, list) and stems
    # transcribe first stem
    midis = transcribe_notes(stems[0], str(out))
    assert midis
    chords = extract_harmony(midis)
    assert isinstance(chords, list)
