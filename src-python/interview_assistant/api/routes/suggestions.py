"""Suggestions API routes."""

from datetime import datetime

from fastapi import APIRouter
from pydantic import BaseModel

import structlog

from interview_assistant.models.suggestion import Suggestion, SuggestionType

logger = structlog.get_logger()

router = APIRouter()


class SuggestionsResponse(BaseModel):
    """Response containing suggestions."""

    suggestions: list[dict]


# Global suggestions storage (will be replaced with proper service)
_suggestions: list[Suggestion] = []


@router.get("/", response_model=SuggestionsResponse)
async def get_suggestions():
    """Get all suggestions for current session."""
    suggestions = [sug.to_dict() for sug in _suggestions]
    return SuggestionsResponse(suggestions=suggestions)


@router.get("/recent", response_model=SuggestionsResponse)
async def get_recent_suggestions(limit: int = 5):
    """Get recent suggestions."""
    recent = _suggestions[-limit:] if _suggestions else []
    suggestions = [sug.to_dict() for sug in recent]
    return SuggestionsResponse(suggestions=suggestions)


@router.delete("/")
async def clear_suggestions():
    """Clear all suggestions."""
    global _suggestions
    count = len(_suggestions)
    _suggestions = []
    logger.info("suggestions_cleared", suggestions_removed=count)
    return {"status": "cleared", "suggestions_removed": count}


def add_suggestion(suggestion: Suggestion) -> None:
    """Add a new suggestion (called internally)."""
    _suggestions.append(suggestion)
    logger.debug(
        "suggestion_added",
        type=suggestion.type.value,
        content=suggestion.content[:50],
    )


def get_all_suggestions() -> list[Suggestion]:
    """Get all suggestions (called internally)."""
    return _suggestions.copy()
