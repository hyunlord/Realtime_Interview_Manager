"""Suggestion-related data models."""

from datetime import datetime
from enum import Enum

from pydantic import BaseModel


class SuggestionType(str, Enum):
    """Type of suggestion."""

    ANSWER = "answer"  # Direct answer suggestion
    TALKING_POINT = "talking_point"  # Key point to mention
    FOLLOW_UP = "follow_up"  # Follow-up question to ask
    CLARIFICATION = "clarification"  # Ask for clarification
    EXAMPLE = "example"  # Suggest an example to use
    STRUCTURE = "structure"  # Suggest answer structure (e.g., STAR method)


class Suggestion(BaseModel):
    """An AI-generated suggestion for the interview."""

    type: SuggestionType
    content: str
    confidence: float = 0.0
    timestamp: datetime
    context_question: str | None = None  # The question this suggestion is for
    keywords: list[str] = []  # Relevant keywords

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "type": self.type.value,
            "content": self.content,
            "confidence": self.confidence,
            "timestamp": self.timestamp.isoformat(),
            "context_question": self.context_question,
            "keywords": self.keywords,
        }
