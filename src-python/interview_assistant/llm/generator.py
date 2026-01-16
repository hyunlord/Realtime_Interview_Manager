"""Response generator for interview suggestions."""

import asyncio
from datetime import datetime
from typing import AsyncIterator

import structlog

from interview_assistant.core.config import settings
from interview_assistant.core.events import EventType, event_bus
from interview_assistant.llm.backends.base import LLMBackendBase
from interview_assistant.llm.backends.claude import ClaudeBackend
from interview_assistant.llm.backends.ollama import OllamaBackend
from interview_assistant.llm.context.manager import ContextManager
from interview_assistant.llm.prompts.builder import PromptBuilder
from interview_assistant.models.suggestion import Suggestion, SuggestionType
from interview_assistant.models.transcript import TranscriptSegment

logger = structlog.get_logger()


class SuggestionGenerator:
    """Generates interview suggestions using LLM."""

    def __init__(
        self,
        context_manager: ContextManager | None = None,
        primary_backend: LLMBackendBase | None = None,
        fallback_backend: LLMBackendBase | None = None,
    ):
        self.context_manager = context_manager or ContextManager()
        self.prompt_builder = PromptBuilder(self.context_manager)

        # Initialize backends
        self.primary_backend = primary_backend
        self.fallback_backend = fallback_backend

        self._setup_backends()

    def _setup_backends(self) -> None:
        """Setup LLM backends based on configuration."""
        if self.primary_backend is None:
            if settings.llm_backend == "ollama":
                self.primary_backend = OllamaBackend()
            elif settings.llm_backend == "claude":
                self.primary_backend = ClaudeBackend()
            else:
                self.primary_backend = OllamaBackend()

        if self.fallback_backend is None:
            # Use Claude as fallback if Ollama is primary
            if settings.llm_backend == "ollama" and settings.claude_api_key:
                self.fallback_backend = ClaudeBackend()

    async def process_transcript(
        self,
        segment: TranscriptSegment,
    ) -> Suggestion | None:
        """
        Process a transcript segment and generate suggestions if needed.

        Only generates suggestions for questions (detected by context manager).
        """
        # Update context
        self.context_manager.add_transcript(segment)

        # Check if this is a question we should respond to
        context = self.context_manager.get_context()

        if not context.current_question:
            return None

        # Only generate for questions
        recent_turns = list(context.recent_turns)
        if not recent_turns or not recent_turns[-1].is_question:
            return None

        # Generate suggestion
        return await self.generate_suggestion()

    async def generate_suggestion(self) -> Suggestion | None:
        """Generate a suggestion based on current context."""
        context = self.context_manager.get_context()

        if not context.current_question:
            logger.debug("no_current_question")
            return None

        # Build prompts
        system_prompt = self.prompt_builder.build_system_prompt()
        user_prompt = self.prompt_builder.build_user_prompt()

        # Emit start event
        await event_bus.emit(
            EventType.LLM_SUGGESTION_START,
            {"question": context.current_question},
        )

        try:
            # Try primary backend
            backend = self.primary_backend

            if not await backend.is_available():
                if self.fallback_backend and await self.fallback_backend.is_available():
                    logger.info("using_fallback_backend")
                    backend = self.fallback_backend
                else:
                    logger.error("no_llm_backend_available")
                    await event_bus.emit(
                        EventType.LLM_SUGGESTION_ERROR,
                        {"error": "No LLM backend available"},
                    )
                    return None

            # Generate response
            response = await backend.generate(
                prompt=user_prompt,
                system_prompt=system_prompt,
                temperature=0.7,
                max_tokens=500,
            )

            # Determine suggestion type based on question type
            suggestion_type = self._get_suggestion_type(context.question_type)

            suggestion = Suggestion(
                type=suggestion_type,
                content=response.content,
                confidence=0.8,  # Could be refined based on model confidence
                timestamp=datetime.now(),
                context_question=context.current_question,
                keywords=self._extract_keywords(response.content),
            )

            # Emit complete event
            await event_bus.emit(
                EventType.LLM_SUGGESTION_COMPLETE,
                suggestion.to_dict(),
            )

            logger.info(
                "suggestion_generated",
                question_type=context.question_type,
                content_length=len(response.content),
            )

            return suggestion

        except Exception as e:
            logger.error("suggestion_generation_error", error=str(e))
            await event_bus.emit(
                EventType.LLM_SUGGESTION_ERROR,
                {"error": str(e)},
            )
            return None

    async def generate_suggestion_stream(
        self,
    ) -> AsyncIterator[str]:
        """Generate a suggestion with streaming output."""
        context = self.context_manager.get_context()

        if not context.current_question:
            return

        system_prompt = self.prompt_builder.build_system_prompt()
        user_prompt = self.prompt_builder.build_user_prompt()

        await event_bus.emit(
            EventType.LLM_SUGGESTION_START,
            {"question": context.current_question},
        )

        try:
            backend = self.primary_backend

            if not await backend.is_available():
                if self.fallback_backend and await self.fallback_backend.is_available():
                    backend = self.fallback_backend
                else:
                    yield "Error: No LLM backend available"
                    return

            async for chunk in backend.generate_stream(
                prompt=user_prompt,
                system_prompt=system_prompt,
                temperature=0.7,
                max_tokens=500,
            ):
                # Emit chunk event
                await event_bus.emit(
                    EventType.LLM_SUGGESTION_CHUNK,
                    {"chunk": chunk},
                )
                yield chunk

            await event_bus.emit(
                EventType.LLM_SUGGESTION_COMPLETE,
                {"question": context.current_question},
            )

        except Exception as e:
            logger.error("stream_generation_error", error=str(e))
            await event_bus.emit(
                EventType.LLM_SUGGESTION_ERROR,
                {"error": str(e)},
            )

    def _get_suggestion_type(self, question_type: str | None) -> SuggestionType:
        """Map question type to suggestion type."""
        mapping = {
            "technical_coding": SuggestionType.ANSWER,
            "technical_system_design": SuggestionType.STRUCTURE,
            "behavioral": SuggestionType.ANSWER,
        }
        return mapping.get(question_type, SuggestionType.TALKING_POINT)

    def _extract_keywords(self, content: str) -> list[str]:
        """Extract keywords from suggestion content."""
        # Simple keyword extraction
        # TODO: Use more sophisticated NLP
        keywords = []

        # Technical terms to look for
        tech_terms = [
            "algorithm", "data structure", "complexity", "optimization",
            "scalability", "distributed", "cache", "database",
            "microservice", "api", "rest", "graphql",
            "star method", "situation", "task", "action", "result",
        ]

        content_lower = content.lower()
        for term in tech_terms:
            if term in content_lower:
                keywords.append(term)

        return keywords[:5]  # Limit to 5 keywords
