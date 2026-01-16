"""Transcript API routes."""

from datetime import datetime

from fastapi import APIRouter
from pydantic import BaseModel

import structlog

from interview_assistant.models.transcript import TranscriptSegment, TranscriptStatus

logger = structlog.get_logger()

router = APIRouter()


class TranscriptResponse(BaseModel):
    """Response containing transcript data."""

    segments: list[dict]
    total_duration: float


# Global transcript storage (will be replaced with proper service)
_transcript_segments: list[TranscriptSegment] = []


@router.get("/", response_model=TranscriptResponse)
async def get_transcript():
    """Get all transcript segments."""
    segments = [seg.to_dict() for seg in _transcript_segments]

    total_duration = 0.0
    if _transcript_segments:
        last_segment = _transcript_segments[-1]
        if last_segment.end_time:
            total_duration = last_segment.end_time

    return TranscriptResponse(segments=segments, total_duration=total_duration)


@router.get("/recent", response_model=TranscriptResponse)
async def get_recent_transcript(limit: int = 10):
    """Get recent transcript segments."""
    recent = _transcript_segments[-limit:] if _transcript_segments else []
    segments = [seg.to_dict() for seg in recent]

    total_duration = 0.0
    if recent:
        last_segment = recent[-1]
        if last_segment.end_time:
            total_duration = last_segment.end_time

    return TranscriptResponse(segments=segments, total_duration=total_duration)


@router.delete("/")
async def clear_transcript():
    """Clear all transcript segments."""
    global _transcript_segments
    count = len(_transcript_segments)
    _transcript_segments = []
    logger.info("transcript_cleared", segments_removed=count)
    return {"status": "cleared", "segments_removed": count}


def add_transcript_segment(segment: TranscriptSegment) -> None:
    """Add a new transcript segment (called internally)."""
    _transcript_segments.append(segment)
    logger.debug(
        "transcript_segment_added",
        text=segment.text[:50],
        status=segment.status.value,
    )


def get_all_segments() -> list[TranscriptSegment]:
    """Get all transcript segments (called internally)."""
    return _transcript_segments.copy()
