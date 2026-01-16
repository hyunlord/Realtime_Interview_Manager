"""Transcript-related data models."""

from datetime import datetime
from enum import Enum

from pydantic import BaseModel


class TranscriptStatus(str, Enum):
    """Status of a transcript segment."""

    PARTIAL = "partial"
    FINAL = "final"


class TranscriptSegment(BaseModel):
    """A segment of transcribed speech."""

    text: str
    status: TranscriptStatus
    timestamp: datetime
    start_time: float  # seconds from session start
    end_time: float | None = None
    confidence: float = 0.0
    language: str | None = None
    speaker: str | None = None  # For future speaker diarization

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "text": self.text,
            "status": self.status.value,
            "timestamp": self.timestamp.isoformat(),
            "start_time": self.start_time,
            "end_time": self.end_time,
            "confidence": self.confidence,
            "language": self.language,
            "speaker": self.speaker,
        }
