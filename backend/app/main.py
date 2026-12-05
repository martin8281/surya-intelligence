"""FastAPI entrypoint for SURYA INTELLIGENCE."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.app.core.config import CORS_ORIGINS
from backend.app.database.seed import seed_database
from backend.app.database.session import SessionLocal
from backend.app.api import (
    routes_advisor,
    routes_battery,
    routes_energy,
    routes_market,
    routes_overview,
    routes_service,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="SURYA INTELLIGENCE API",
    description="From Data to Decisions. Smarter Energy for a Brighter Tomorrow.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(routes_overview.router)
app.include_router(routes_battery.router)
app.include_router(routes_service.router)
app.include_router(routes_energy.router)
app.include_router(routes_market.router)
app.include_router(routes_advisor.router)

FRONTEND_DIST = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if FRONTEND_DIST.exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        candidate = FRONTEND_DIST / full_path
        if full_path and candidate.exists() and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html")
