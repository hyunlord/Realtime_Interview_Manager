"""FastAPI application factory."""

from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from interview_assistant.api.routes import audio, session, suggestions, transcript
from interview_assistant.api.websocket import ws_router
from interview_assistant.core.config import settings
from interview_assistant.core.events import event_bus
from interview_assistant.core.logging import setup_logging

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management."""
    # Startup
    setup_logging(debug=settings.debug)
    logger.info("starting_interview_assistant", version="0.1.0")

    await event_bus.start()
    logger.info("event_bus_started")

    yield

    # Shutdown
    await event_bus.stop()
    logger.info("interview_assistant_stopped")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="Interview Assistant API",
        description="Real-time interview coaching with AI-powered suggestions",
        version="0.1.0",
        lifespan=lifespan,
    )

    # CORS middleware for Tauri frontend
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Tauri uses custom protocol
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Include routers
    app.include_router(ws_router, prefix="/ws", tags=["websocket"])
    app.include_router(audio.router, prefix="/api/audio", tags=["audio"])
    app.include_router(session.router, prefix="/api/session", tags=["session"])
    app.include_router(transcript.router, prefix="/api/transcript", tags=["transcript"])
    app.include_router(suggestions.router, prefix="/api/suggestions", tags=["suggestions"])

    @app.get("/health")
    async def health_check():
        """Health check endpoint."""
        return {"status": "healthy", "version": "0.1.0"}

    return app
