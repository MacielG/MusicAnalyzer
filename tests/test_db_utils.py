import pytest
from src.api.database import init_db, get_db_context, Track

def test_init_db_and_context():
    # Testa inicialização do banco e contexto
    init_db()
    with get_db_context() as db:
        track = Track(filename="test_ctx.mp3")
        db.add(track)
        db.commit()
        db.refresh(track)
        assert track.id is not None
        assert track.filename == "test_ctx.mp3"
