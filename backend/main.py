"""
Voice AI Agent — FastAPI Application Entry Point.

This module bootstraps the FastAPI application with:
- CORS middleware for cross-origin frontend development
- Static file serving for the frontend SPA
- Router registration for scenarios and sessions
- Logging configuration
"""

from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path

from backend.config import settings
from backend.routers import sessions, scenarios

# ──────────────────────────────────────────────
# Logging
# ──────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(levelname)-8s │ %(name)s │ %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────
# Application factory
# ──────────────────────────────────────────────

app = FastAPI(
    title="Voice AI Agent",
    description=(
        "A browser-based voice AI agent platform powered by OpenAI Realtime API. "
        "Supports multiple conversation scenarios including appointment reminders, "
        "lead qualification, CSAT surveys, payment follow-ups, and event registration. "
        "Uses WebRTC for direct browser-to-OpenAI audio streaming."
    ),
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ──────────────────────────────────────────────
# Middleware
# ──────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ──────────────────────────────────────────────
# Routers
# ──────────────────────────────────────────────

app.include_router(scenarios.router, prefix="/api")
app.include_router(sessions.router, prefix="/api")

# ──────────────────────────────────────────────
# Static files & SPA fallback
# ──────────────────────────────────────────────

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.get("/", include_in_schema=False)
async def serve_frontend() -> FileResponse:
    """Serve the frontend SPA index.html."""
    return FileResponse(str(FRONTEND_DIR / "index.html"))


# ──────────────────────────────────────────────
# Health check
# ──────────────────────────────────────────────

@app.get("/health", tags=["System"], summary="Health check")
async def health_check() -> dict:
    """Return application health status and configuration info."""
    return {
        "status": "healthy",
        "version": "2.0.0",
        "openai_configured": bool(settings.OPENAI_API_KEY),
    }


# ──────────────────────────────────────────────
# Startup event
# ──────────────────────────────────────────────

@app.on_event("startup")
async def startup_event() -> None:
    """Log startup info and validate configuration."""
    logger.info("═" * 60)
    logger.info("  Voice AI Agent v2.0 — OpenAI Realtime + WebRTC")
    logger.info("═" * 60)
    logger.info("  Docs:     http://%s:%s/docs", settings.HOST, settings.PORT)
    logger.info("  Frontend: http://%s:%s/", settings.HOST, settings.PORT)
    logger.info("  CORS origins: %s", settings.CORS_ORIGINS)

    if not settings.OPENAI_API_KEY:
        logger.warning("⚠  OPENAI_API_KEY is not set — sessions will fail")

    logger.info("═" * 60)
