import pytest
from fastapi.testclient import TestClient
from src.api.main import app

client = TestClient(app)

def test_upload_track_invalid_format():
    with open("input/test.mp3", "rb") as f:
        response = client.post("/api/v1/tracks", files={"file": ("test.txt", f, "text/plain")})
    assert response.status_code == 400
    assert "Formato de arquivo não suportado" in response.text

def test_get_analysis_not_found():
    response = client.get("/api/v1/tracks/999/analysis")
    assert response.status_code == 404
    assert "Análise não encontrada" in response.text

def test_get_track_not_found():
    response = client.get("/api/v1/tracks/999")
    assert response.status_code == 404
    assert "Track não encontrada" in response.text
