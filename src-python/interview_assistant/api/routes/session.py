"""Interview session API routes."""

from datetime import datetime

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

import structlog

from interview_assistant.models.session import InterviewSession, InterviewType

logger = structlog.get_logger()

router = APIRouter()


class SessionCreateRequest(BaseModel):
    """Request to create a new session."""

    company: str | None = None
    position: str | None = None
    interview_type: InterviewType = InterviewType.UNKNOWN
    language: str = "en"


class SessionUpdateRequest(BaseModel):
    """Request to update session details."""

    company: str | None = None
    position: str | None = None
    interview_type: InterviewType | None = None
    notes: str | None = None


# Global session state (will be replaced with proper service)
_current_session: InterviewSession | None = None


@router.post("/start", response_model=dict)
async def start_session(request: SessionCreateRequest):
    """Start a new interview session."""
    global _current_session

    if _current_session and _current_session.is_active:
        raise HTTPException(status_code=400, detail="Session already active")

    _current_session = InterviewSession(
        company=request.company,
        position=request.position,
        interview_type=request.interview_type,
        language=request.language,
    )

    logger.info(
        "session_started",
        session_id=_current_session.id,
        interview_type=request.interview_type.value,
    )

    return _current_session.to_dict()


@router.post("/end", response_model=dict)
async def end_session():
    """End the current interview session."""
    global _current_session

    if not _current_session or not _current_session.is_active:
        raise HTTPException(status_code=400, detail="No active session")

    _current_session.end_session()

    logger.info(
        "session_ended",
        session_id=_current_session.id,
        duration_seconds=_current_session.duration_seconds,
    )

    return _current_session.to_dict()


@router.get("/current", response_model=dict | None)
async def get_current_session():
    """Get the current session details."""
    if not _current_session:
        return None
    return _current_session.to_dict()


@router.patch("/current", response_model=dict)
async def update_current_session(request: SessionUpdateRequest):
    """Update the current session details."""
    global _current_session

    if not _current_session:
        raise HTTPException(status_code=404, detail="No active session")

    if request.company is not None:
        _current_session.company = request.company
    if request.position is not None:
        _current_session.position = request.position
    if request.interview_type is not None:
        _current_session.interview_type = request.interview_type
    if request.notes is not None:
        _current_session.notes = request.notes

    logger.info("session_updated", session_id=_current_session.id)

    return _current_session.to_dict()
