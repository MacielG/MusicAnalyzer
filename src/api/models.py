from pydantic import BaseModel
from typing import Optional, Dict, Any

class TrackCreate(BaseModel):
	filename: str

class Track(BaseModel):
	id: int
	filename: str
	status: Optional[str] = "pending"
	created_at: Optional[Any] = None
	updated_at: Optional[Any] = None
	analysis: Optional[Dict[str, Any]] = None

	class Config:
		orm_mode = True
		json_encoders = {
			__import__('datetime').datetime: lambda v: v.isoformat() if v else None
		}

class AnalysisResult(BaseModel):
	bpm: Optional[float]
	chords: Optional[list]
	midi: Optional[str]
	stems: Optional[Dict[str, str]]