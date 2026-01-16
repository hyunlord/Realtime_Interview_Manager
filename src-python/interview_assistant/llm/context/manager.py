"""Context management for interview conversations."""

from collections import deque
from dataclasses import dataclass, field
from datetime import datetime

import structlog

from interview_assistant.core.config import settings
from interview_assistant.models.session import InterviewType
from interview_assistant.models.transcript import TranscriptSegment

logger = structlog.get_logger()


@dataclass
class ConversationTurn:
    """A single turn in the conversation."""

    text: str
    timestamp: datetime
    speaker: str = "unknown"  # "interviewer" or "candidate"
    is_question: bool = False


@dataclass
class InterviewContext:
    """Full context for the current interview."""

    # Recent conversation (verbatim)
    recent_turns: deque[ConversationTurn] = field(
        default_factory=lambda: deque(maxlen=10)
    )

    # Summarized older conversation
    summary: str = ""

    # Extracted key facts
    facts: dict[str, str] = field(default_factory=dict)

    # Interview metadata
    interview_type: InterviewType = InterviewType.UNKNOWN
    company: str | None = None
    position: str | None = None
    language: str = "en"

    # Current question being asked
    current_question: str | None = None
    question_type: str | None = None


class ContextManager:
    """
    Manages conversation context using hierarchical memory.

    Implements a sliding window + summarization approach:
    - Recent turns: Verbatim last N exchanges
    - Summary: Compressed older conversation
    - Facts: Key extracted information
    """

    def __init__(
        self,
        max_recent_turns: int | None = None,
        summary_threshold: int | None = None,
    ):
        self.max_recent_turns = max_recent_turns or settings.max_context_turns
        self.summary_threshold = summary_threshold or settings.context_summary_threshold

        self._context = InterviewContext(
            recent_turns=deque(maxlen=self.max_recent_turns)
        )
        self._turn_count = 0
        self._pending_summary: list[ConversationTurn] = []

    def add_transcript(self, segment: TranscriptSegment) -> None:
        """Add a new transcript segment to the context."""
        # Detect if this is likely a question
        is_question = self._is_question(segment.text)

        turn = ConversationTurn(
            text=segment.text,
            timestamp=segment.timestamp,
            speaker=segment.speaker or "unknown",
            is_question=is_question,
        )

        # If it's a question, update current question
        if is_question:
            self._context.current_question = segment.text
            self._detect_question_type(segment.text)

        # Add to recent turns
        if len(self._context.recent_turns) >= self.max_recent_turns:
            # Move oldest to pending summary
            oldest = self._context.recent_turns[0]
            self._pending_summary.append(oldest)

        self._context.recent_turns.append(turn)
        self._turn_count += 1

        # Summarize if we have enough pending
        if len(self._pending_summary) >= self.summary_threshold:
            self._summarize_pending()

        # Extract facts from the new turn
        self._extract_facts(segment.text)

        logger.debug(
            "context_updated",
            recent_turns=len(self._context.recent_turns),
            pending_summary=len(self._pending_summary),
            is_question=is_question,
        )

    def _is_question(self, text: str) -> bool:
        """Detect if the text is likely a question."""
        text = text.strip().lower()

        # Check for question marks
        if text.endswith("?"):
            return True

        # Check for question words
        question_starters = [
            "what", "how", "why", "when", "where", "who", "which",
            "can you", "could you", "would you", "tell me", "describe",
            "explain", "walk me through", "give me an example",
            # Korean question patterns
            "뭐", "어떻게", "왜", "언제", "어디", "누가",
            "말씀해", "설명해", "얘기해",
        ]

        for starter in question_starters:
            if text.startswith(starter):
                return True

        return False

    def _detect_question_type(self, text: str) -> None:
        """Detect the type of interview question."""
        text = text.lower()

        # Technical coding patterns
        coding_patterns = [
            "implement", "write", "code", "function", "algorithm",
            "time complexity", "space complexity", "optimize",
            "data structure", "leetcode", "array", "linked list",
            "tree", "graph", "dynamic programming",
        ]

        # System design patterns
        design_patterns = [
            "design", "architect", "scale", "distributed",
            "database", "api", "microservice", "load balancer",
            "cache", "message queue", "million users",
        ]

        # Behavioral patterns
        behavioral_patterns = [
            "tell me about a time", "describe a situation",
            "give me an example", "how do you handle",
            "what would you do", "challenge", "conflict",
            "team", "leadership", "failure", "success",
            "strength", "weakness",
        ]

        # Check patterns
        for pattern in coding_patterns:
            if pattern in text:
                self._context.question_type = "technical_coding"
                return

        for pattern in design_patterns:
            if pattern in text:
                self._context.question_type = "technical_system_design"
                return

        for pattern in behavioral_patterns:
            if pattern in text:
                self._context.question_type = "behavioral"
                return

        self._context.question_type = "general"

    def _summarize_pending(self) -> None:
        """Summarize pending conversation turns."""
        if not self._pending_summary:
            return

        # Simple concatenation for now
        # TODO: Use LLM for intelligent summarization
        texts = [turn.text for turn in self._pending_summary]
        new_summary = " | ".join(texts)

        if self._context.summary:
            self._context.summary += " || " + new_summary
        else:
            self._context.summary = new_summary

        self._pending_summary.clear()
        logger.debug("context_summarized")

    def _extract_facts(self, text: str) -> None:
        """Extract key facts from text."""
        # Simple pattern matching for now
        # TODO: Use LLM for intelligent fact extraction

        text_lower = text.lower()

        # Company mentions
        company_indicators = ["at ", "for ", "with ", "company"]
        for indicator in company_indicators:
            if indicator in text_lower:
                # This is a simplification - real implementation would use NER
                pass

        # Technical skills
        skills = [
            "python", "javascript", "java", "c++", "rust", "go",
            "react", "vue", "angular", "node", "django", "flask",
            "kubernetes", "docker", "aws", "gcp", "azure",
            "machine learning", "deep learning", "ai",
        ]

        mentioned_skills = []
        for skill in skills:
            if skill in text_lower:
                mentioned_skills.append(skill)

        if mentioned_skills:
            existing = self._context.facts.get("skills", "")
            all_skills = set(existing.split(", ") if existing else [])
            all_skills.update(mentioned_skills)
            self._context.facts["skills"] = ", ".join(sorted(all_skills))

    def set_interview_metadata(
        self,
        interview_type: InterviewType | None = None,
        company: str | None = None,
        position: str | None = None,
        language: str | None = None,
    ) -> None:
        """Set interview metadata."""
        if interview_type:
            self._context.interview_type = interview_type
        if company:
            self._context.company = company
        if position:
            self._context.position = position
        if language:
            self._context.language = language

    def get_context(self) -> InterviewContext:
        """Get the current context."""
        return self._context

    def build_prompt_context(self) -> str:
        """Build context string for LLM prompts."""
        parts = []

        # Interview metadata
        if self._context.company or self._context.position:
            meta = []
            if self._context.company:
                meta.append(f"Company: {self._context.company}")
            if self._context.position:
                meta.append(f"Position: {self._context.position}")
            parts.append("Interview: " + ", ".join(meta))

        # Interview type
        if self._context.interview_type != InterviewType.UNKNOWN:
            parts.append(f"Type: {self._context.interview_type.value}")

        # Key facts
        if self._context.facts:
            facts_str = ", ".join(f"{k}: {v}" for k, v in self._context.facts.items())
            parts.append(f"Key Facts: {facts_str}")

        # Summary of older conversation
        if self._context.summary:
            parts.append(f"Earlier Discussion: {self._context.summary[:500]}...")

        # Recent conversation
        if self._context.recent_turns:
            recent = []
            for turn in self._context.recent_turns:
                prefix = "[Q]" if turn.is_question else "[A]"
                recent.append(f"{prefix} {turn.text}")
            parts.append("Recent Conversation:\n" + "\n".join(recent))

        # Current question
        if self._context.current_question:
            parts.append(f"\nCurrent Question: {self._context.current_question}")
            if self._context.question_type:
                parts.append(f"Question Type: {self._context.question_type}")

        return "\n\n".join(parts)

    def clear(self) -> None:
        """Clear all context."""
        self._context = InterviewContext(
            recent_turns=deque(maxlen=self.max_recent_turns)
        )
        self._turn_count = 0
        self._pending_summary.clear()
