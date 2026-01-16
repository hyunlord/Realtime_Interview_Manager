"""Interview session data models."""

from datetime import datetime
from enum import Enum
from uuid import uuid4

from pydantic import BaseModel, Field


class InterviewType(str, Enum):
    """Type of interview being conducted."""

    UNKNOWN = "unknown"
    TECHNICAL_CODING = "technical_coding"
    TECHNICAL_SYSTEM_DESIGN = "technical_system_design"
    BEHAVIORAL = "behavioral"
    MIXED = "mixed"


class InterviewSession(BaseModel):
    """An interview session with all its metadata."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    started_at: datetime = Field(default_factory=datetime.now)
    ended_at: datetime | None = None
    interview_type: InterviewType = InterviewType.UNKNOWN
    company: str | None = None
    position: str | None = None
    language: str = "en"  # Primary language of the interview
    notes: str = ""

    # Statistics
    total_questions: int = 0
    suggestions_generated: int = 0
    total_duration_seconds: float = 0.0

    @property
    def is_active(self) -> bool:
        """Check if the session is still active."""
        return self.ended_at is None

    @property
    def duration_seconds(self) -> float:
        """Get the current duration of the session."""
        if self.ended_at:
            return (self.ended_at - self.started_at).total_seconds()
        return (datetime.now() - self.started_at).total_seconds()

    def end_session(self) -> None:
        """End the session."""
        self.ended_at = datetime.now()
        self.total_duration_seconds = self.duration_seconds

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "id": self.id,
            "started_at": self.started_at.isoformat(),
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
            "interview_type": self.interview_type.value,
            "company": self.company,
            "position": self.position,
            "language": self.language,
            "notes": self.notes,
            "is_active": self.is_active,
            "duration_seconds": self.duration_seconds,
            "total_questions": self.total_questions,
            "suggestions_generated": self.suggestions_generated,
        }
