import pytest
from src.api.database import Track, init_db, get_db_context
import os

def test_db_create_and_update():
    init_db()
    with get_db_context() as db:
        track = Track(filename="test_db.mp3")
        db.add(track)
        db.commit()
        db.refresh(track)
        assert track.id is not None
        assert track.status == "pending"
        # Atualiza status
        track.status = "completed"
        db.commit()
        db.refresh(track)
        assert track.status == "completed"

def test_db_analysis_field():
    init_db()
    with get_db_context() as db:
        track = Track(filename="test_analysis.mp3", analysis={"bpm": 120, "chords": ["C", "G"]})
        db.add(track)
        db.commit()
        db.refresh(track)
        assert track.analysis["bpm"] == 120
        assert "C" in track.analysis["chords"]
