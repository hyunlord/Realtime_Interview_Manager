"""Audio capture API routes."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

import structlog

logger = structlog.get_logger()

router = APIRouter()


class AudioSourceResponse(BaseModel):
    """Response for available audio sources."""

    sources: list[dict]


class CaptureStartRequest(BaseModel):
    """Request to start audio capture."""

    source_id: str | None = None


class CaptureStatusResponse(BaseModel):
    """Response for capture status."""

    is_capturing: bool
    source: str | None
    sample_rate: int
    channels: int


# Global capture state (will be replaced with proper service)
_capture_state = {
    "is_capturing": False,
    "source": None,
}


@router.get("/sources", response_model=AudioSourceResponse)
async def get_audio_sources():
    """Get available audio capture sources."""
    # TODO: Implement actual audio source enumeration
    sources = [
        {"id": "system", "name": "System Audio", "type": "system"},
        {"id": "microphone", "name": "Default Microphone", "type": "microphone"},
    ]
    return AudioSourceResponse(sources=sources)


@router.post("/capture/start")
async def start_capture(request: CaptureStartRequest):
    """Start audio capture."""
    if _capture_state["is_capturing"]:
        raise HTTPException(status_code=400, detail="Capture already in progress")

    _capture_state["is_capturing"] = True
    _capture_state["source"] = request.source_id or "system"

    logger.info("audio_capture_started", source=_capture_state["source"])
    return {"status": "started", "source": _capture_state["source"]}


@router.post("/capture/stop")
async def stop_capture():
    """Stop audio capture."""
    if not _capture_state["is_capturing"]:
        raise HTTPException(status_code=400, detail="No capture in progress")

    _capture_state["is_capturing"] = False
    source = _capture_state["source"]
    _capture_state["source"] = None

    logger.info("audio_capture_stopped", source=source)
    return {"status": "stopped"}


@router.get("/capture/status", response_model=CaptureStatusResponse)
async def get_capture_status():
    """Get current capture status."""
    return CaptureStatusResponse(
        is_capturing=_capture_state["is_capturing"],
        source=_capture_state["source"],
        sample_rate=16000,
        channels=1,
    )
