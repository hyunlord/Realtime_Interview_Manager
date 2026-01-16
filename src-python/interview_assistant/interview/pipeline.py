"""Main interview processing pipeline."""

import asyncio
from datetime import datetime

import structlog

from interview_assistant.audio.capture import get_audio_capture
from interview_assistant.audio.capture.base import AudioCaptureBase
from interview_assistant.core.config import settings
from interview_assistant.core.events import EventType, event_bus
from interview_assistant.llm.context.manager import ContextManager
from interview_assistant.llm.generator import SuggestionGenerator
from interview_assistant.models.session import InterviewSession, InterviewType
from interview_assistant.models.transcript import TranscriptSegment
from interview_assistant.stt.transcriber import RealtimeTranscriber

logger = structlog.get_logger()


class InterviewPipeline:
    """
    Main pipeline orchestrating the interview assistant.

    Pipeline flow:
    Audio Capture → VAD → STT → Context Management → LLM → Suggestions
    """

    def __init__(
        self,
        audio_capture: AudioCaptureBase | None = None,
        transcriber: RealtimeTranscriber | None = None,
        context_manager: ContextManager | None = None,
        suggestion_generator: SuggestionGenerator | None = None,
    ):
        # Initialize components
        self.audio_capture = audio_capture
        self.transcriber = transcriber
        self.context_manager = context_manager or ContextManager()
        self.suggestion_generator = suggestion_generator or SuggestionGenerator(
            context_manager=self.context_manager
        )

        # Session state
        self._session: InterviewSession | None = None
        self._is_running = False
        self._pipeline_task: asyncio.Task | None = None

    async def start(
        self,
        audio_source: str | None = None,
        company: str | None = None,
        position: str | None = None,
        interview_type: InterviewType = InterviewType.UNKNOWN,
        language: str = "en",
    ) -> InterviewSession:
        """
        Start the interview pipeline.

        Args:
            audio_source: Audio source ID (None for default system audio)
            company: Company name for context
            position: Position for context
            interview_type: Type of interview
            language: Primary language ('en' or 'ko')

        Returns:
            The created InterviewSession
        """
        if self._is_running:
            raise RuntimeError("Pipeline already running")

        logger.info(
            "starting_interview_pipeline",
            audio_source=audio_source,
            interview_type=interview_type.value,
            language=language,
        )

        # Create session
        self._session = InterviewSession(
            company=company,
            position=position,
            interview_type=interview_type,
            language=language,
        )

        # Set context metadata
        self.context_manager.set_interview_metadata(
            interview_type=interview_type,
            company=company,
            position=position,
            language=language,
        )

        # Initialize audio capture if not provided
        if self.audio_capture is None:
            self.audio_capture = get_audio_capture()

        # Initialize transcriber if not provided
        if self.transcriber is None:
            self.transcriber = RealtimeTranscriber(language=language)

        # Start audio capture
        await self.audio_capture.start_capture(audio_source)

        # Start pipeline processing
        self._is_running = True
        self._pipeline_task = asyncio.create_task(self._run_pipeline())

        # Emit session started event
        await event_bus.emit(
            EventType.SESSION_STARTED,
            self._session.to_dict(),
        )

        logger.info("interview_pipeline_started", session_id=self._session.id)
        return self._session

    async def stop(self) -> InterviewSession | None:
        """Stop the interview pipeline."""
        if not self._is_running:
            return None

        logger.info("stopping_interview_pipeline")

        self._is_running = False

        # Stop audio capture
        if self.audio_capture:
            await self.audio_capture.stop_capture()

        # Stop transcriber
        if self.transcriber:
            await self.transcriber.stop()

        # Cancel pipeline task
        if self._pipeline_task:
            self._pipeline_task.cancel()
            try:
                await self._pipeline_task
            except asyncio.CancelledError:
                pass

        # End session
        if self._session:
            self._session.end_session()
            await event_bus.emit(
                EventType.SESSION_ENDED,
                self._session.to_dict(),
            )

        logger.info(
            "interview_pipeline_stopped",
            session_id=self._session.id if self._session else None,
            duration=self._session.duration_seconds if self._session else 0,
        )

        return self._session

    async def _run_pipeline(self) -> None:
        """Main pipeline processing loop."""
        try:
            # Get audio stream
            audio_stream = self.audio_capture.capture_stream()

            # Process transcriptions
            async for segment in self.transcriber.process_audio_stream(audio_stream):
                if not self._is_running:
                    break

                # Update session statistics
                if self._session:
                    self._session.total_questions += 1 if self._is_question(segment.text) else 0

                # Generate suggestions for questions
                suggestion = await self.suggestion_generator.process_transcript(segment)

                if suggestion and self._session:
                    self._session.suggestions_generated += 1

                logger.debug(
                    "pipeline_processed_segment",
                    text=segment.text[:50],
                    has_suggestion=suggestion is not None,
                )

        except asyncio.CancelledError:
            logger.debug("pipeline_cancelled")
        except Exception as e:
            logger.error("pipeline_error", error=str(e))
            await event_bus.emit(
                EventType.AUDIO_CAPTURE_ERROR,
                {"error": str(e)},
            )

    def _is_question(self, text: str) -> bool:
        """Check if text is likely a question."""
        text = text.strip().lower()
        if text.endswith("?"):
            return True

        question_starters = [
            "what", "how", "why", "when", "where", "who", "which",
            "can you", "could you", "would you", "tell me", "describe",
        ]

        for starter in question_starters:
            if text.startswith(starter):
                return True

        return False

    @property
    def is_running(self) -> bool:
        """Check if the pipeline is running."""
        return self._is_running

    @property
    def session(self) -> InterviewSession | None:
        """Get the current session."""
        return self._session


# Global pipeline instance
_pipeline: InterviewPipeline | None = None


def get_pipeline() -> InterviewPipeline:
    """Get or create the global pipeline instance."""
    global _pipeline
    if _pipeline is None:
        _pipeline = InterviewPipeline()
    return _pipeline
