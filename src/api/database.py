from sqlalchemy import create_engine, Column, Integer, String, DateTime, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import os
from dotenv import load_dotenv
from contextlib import contextmanager

load_dotenv()

# Prefer DATABASE_URL da env; por segurança não embutir credenciais no código.
# Se não definido, usar um SQLite local para desenvolvimento/testes.
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    DATABASE_URL = f"sqlite:///./music_analyzer_dev.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if DATABASE_URL.startswith('sqlite') else {})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Track(Base):
    __tablename__ = "tracks"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, index=True)
    status = Column(String, default="pending")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    analysis = Column(JSON)

def init_db():
    Base.metadata.create_all(bind=engine)

# Mantém o contextmanager para uso interno/contexto
@contextmanager
def get_db_context():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Adiciona função para uso com FastAPI (yield)
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()