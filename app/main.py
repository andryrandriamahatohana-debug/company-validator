"""
Point d'entrée principal — FastAPI application.
"""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import router
from app.core.logger import logger

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 Company Validator démarré")
    logger.info(f"   Interface : http://localhost:8000")
    logger.info(f"   API docs  : http://localhost:8000/docs")
    yield
    logger.info("👋 Arrêt du serveur")


app = FastAPI(
    title="Company Validator",
    description="Validation automatique de fiches entreprises (site web + email)",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes API
app.include_router(router, prefix="/api")

# Fichiers statiques
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    @app.get("/")
    async def serve_ui():
        return FileResponse(str(STATIC_DIR / "index.html"))
