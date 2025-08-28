from fastapi import FastAPI
from src.api.routes import router
from src.api.database import init_db
import uvicorn

app = FastAPI(title="MusicAnalyzer API", version="0.1.0")

app.include_router(router, prefix="/api/v1")

@app.on_event("startup")
async def startup_event():
    # init_db pode executar operações de IO/DB que são síncronas; garantir que
    # não bloqueiem o loop async do FastAPI usando anyio.to_thread.run_sync
    try:
        import anyio
        await anyio.to_thread.run_sync(init_db)
    except Exception:
        # fallback simples caso anyio não esteja disponível
        init_db()

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)