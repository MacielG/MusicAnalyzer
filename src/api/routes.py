from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from src.api.models import Track, TrackCreate, AnalysisResult
from src.api.database import get_db, Track as TrackModel
from src.tasks.audio_tasks import process_audio
import os
from datetime import datetime

router = APIRouter()

@router.post("/tracks", response_model=Track)
async def upload_track(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file.filename.endswith((".mp3", ".wav", ".flac")):
        raise HTTPException(status_code=400, detail="Formato de arquivo não suportado")
    
    os.makedirs("input", exist_ok=True)
    file_path = f"input/{file.filename}"
    with open(file_path, "wb") as f:
        f.write(await file.read())
    
    track = TrackModel(filename=file.filename)
    db.add(track)
    db.commit()
    db.refresh(track)
    
    process_audio.delay(track.id, file_path)
    
    return track

@router.get("/tracks/{track_id}", response_model=Track)
async def get_track(track_id: int, db: Session = Depends(get_db)):
    track = db.query(TrackModel).filter(TrackModel.id == track_id).first()
    if not track:
        raise HTTPException(status_code=404, detail="Track não encontrada")
    return track

@router.get("/tracks/{track_id}/analysis", response_model=AnalysisResult)
async def get_analysis(track_id: int, db: Session = Depends(get_db)):
    track = db.query(TrackModel).filter(TrackModel.id == track_id).first()
    if not track or not track.analysis:
        raise HTTPException(status_code=404, detail="Análise não encontrada")
    return AnalysisResult(**track.analysis)