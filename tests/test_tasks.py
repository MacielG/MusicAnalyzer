import pytest
from src.tasks.audio_tasks import process_audio
from src.api.database import Track, init_db, get_db_context
import os

def test_process_audio_success():
    # Setup: cria track fake no banco
    init_db()
    audio_path = "input/test.mp3"
    with get_db_context() as db:
        track = Track(filename="test.mp3")
        db.add(track)
        db.commit()
        db.refresh(track)
        track_id = track.id
    # Executa tarefa
    process_audio(track_id, audio_path)
    with get_db_context() as db:
        track = db.query(Track).filter(Track.id == track_id).first()
        assert track.status == "completed"
        assert track.analysis is not None
        assert "bpm" in track.analysis
        assert "chords" in track.analysis

def test_process_audio_fail():
    # Track com arquivo inexistente
    init_db()
    with get_db_context() as db:
        track = Track(filename="invalido.mp3")
        db.add(track)
        db.commit()
        db.refresh(track)
        track_id = track.id
    # Simular que process_audio lança FileNotFoundError ao tentar processar arquivo inexistente
    import pytest
    with pytest.raises(FileNotFoundError):
        process_audio(track_id, "input/invalido.mp3")

    # Após a exceção, garantir que o estado no DB foi atualizado para 'failed' (se a função faz isso)
    with get_db_context() as db:
        track = db.query(Track).filter(Track.id == track_id).first()
        # Se a implementação atual não atualizar status em caso de exceção, falhe o teste para forçar correção
        assert track is not None
        assert track.status == "failed"
