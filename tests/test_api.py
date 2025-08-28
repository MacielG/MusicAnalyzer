import pytest
from fastapi.testclient import TestClient
from src.api.main import app

client = TestClient(app)

def test_upload_track():
    with open("input/test.mp3", "rb") as f:
        response = client.post("/api/v1/tracks", files={"file": ("test.mp3", f, "audio/mpeg")})
    assert response.status_code == 200
    assert response.json()["filename"] == "test.mp3"

def test_get_track():
    response = client.get("/api/v1/tracks/1")
    assert response.status_code in [200, 404]