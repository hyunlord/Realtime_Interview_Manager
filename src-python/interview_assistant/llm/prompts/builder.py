"""Prompt builder for interview assistance."""

from interview_assistant.llm.context.manager import ContextManager
from interview_assistant.llm.prompts.templates.base import (
    get_question_type_prompt,
    get_system_prompt,
)


class PromptBuilder:
    """Builds prompts for interview assistance."""

    def __init__(self, context_manager: ContextManager):
        self.context_manager = context_manager

    def build_system_prompt(self) -> str:
        """Build the complete system prompt."""
        context = self.context_manager.get_context()
        language = context.language

        # Base system prompt
        parts = [get_system_prompt(language)]

        # Question-type specific prompt
        if context.question_type:
            parts.append(get_question_type_prompt(context.question_type, language))

        return "\n\n".join(parts)

    def build_user_prompt(self) -> str:
        """Build the user prompt with context."""
        # Get context string
        context_str = self.context_manager.build_prompt_context()
        context = self.context_manager.get_context()

        # Build request
        if context.language == "ko":
            request = "위 맥락을 바탕으로, 이 질문에 대한 답변 제안을 해주세요. 간결하고 실행 가능하게 작성해주세요."
        else:
            request = "Based on the context above, provide answer suggestions for this question. Be concise and actionable."

        return f"{context_str}\n\n{request}"

    def build_quick_suggestion_prompt(self, question: str, language: str = "en") -> str:
        """Build a quick suggestion prompt without full context."""
        if language == "ko":
            return f"""면접 질문: {question}

이 질문에 대한 빠른 답변 제안을 해주세요:
1. 답변의 핵심 구조
2. 2-3개의 구체적인 포인트
3. 언급할 예시 (있다면)

간결하게 작성해주세요."""
        else:
            return f"""Interview question: {question}

Provide quick answer suggestions for this question:
1. Key structure for the answer
2. 2-3 specific points to make
3. An example to mention (if applicable)

Be concise."""

    def build_clarification_prompt(self, transcript: str, language: str = "en") -> str:
        """Build a prompt to suggest clarification questions."""
        if language == "ko":
            return f"""면접관 질문: {transcript}

질문이 모호하거나 더 명확히 해야 할 부분이 있다면, 물어볼 수 있는 명확화 질문을 1-2개 제안해주세요.

질문이 충분히 명확하다면 "질문이 명확합니다"라고 답해주세요."""
        else:
            return f"""Interviewer's question: {transcript}

If the question is ambiguous or needs clarification, suggest 1-2 clarifying questions to ask.

If the question is clear enough, respond with "Question is clear"."""
