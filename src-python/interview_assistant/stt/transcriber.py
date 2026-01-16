"""Main transcription orchestrator."""

import asyncio
from datetime import datetime
from typing import AsyncIterator

import numpy as np
import structlog

from interview_assistant.audio.buffer import SpeechAccumulator
from interview_assistant.audio.vad import SileroVAD
from interview_assistant.core.config import settings
from interview_assistant.core.events import EventType, event_bus
from interview_assistant.models.audio import AudioChunk
from interview_assistant.models.transcript import TranscriptSegment, TranscriptStatus
from interview_assistant.stt.backends.base import STTBackendBase
from interview_assistant.stt.backends.faster_whisper import FasterWhisperBackend

logger = structlog.get_logger()


class RealtimeTranscriber:
    """Real-time transcription with VAD and speech accumulation."""

    def __init__(
        self,
        backend: STTBackendBase | None = None,
        vad: SileroVAD | None = None,
        language: str | None = None,
    ):
        self.backend = backend or FasterWhisperBackend(
            model_size=settings.whisper_model,
            device=settings.whisper_device,
            compute_type=settings.whisper_compute_type,
        )
        self.vad = vad or SileroVAD(
            threshold=settings.vad_threshold,
            sample_rate=settings.sample_rate,
        )
        self.language = language or settings.whisper_language

        self._accumulator = SpeechAccumulator(
            min_speech_duration_ms=500,
            max_speech_duration_ms=30000,
            sample_rate=settings.sample_rate,
        )

        self._is_running = False
        self._session_start_time: datetime | None = None
        self._last_transcript: str = ""

    async def start(self) -> None:
        """Start the transcriber."""
        if self._is_running:
            return

        logger.info("starting_transcriber")
        await self.backend.load_model()
        self._is_running = True
        self._session_start_time = datetime.now()
        logger.info("transcriber_started")

    async def stop(self) -> None:
        """Stop the transcriber."""
        if not self._is_running:
            return

        self._is_running = False

        # Process any remaining audio
        if not self._accumulator.is_empty:
            await self._transcribe_accumulated()

        logger.info("transcriber_stopped")

    async def process_audio_stream(
        self,
        audio_stream: AsyncIterator[AudioChunk],
    ) -> AsyncIterator[TranscriptSegment]:
        """
        Process an audio stream and yield transcript segments.

        This is the main processing loop that:
        1. Receives audio chunks
        2. Detects speech using VAD
        3. Accumulates speech segments
        4. Triggers transcription on speech boundaries
        """
        await self.start()

        try:
            async for chunk in audio_stream:
                if not self._is_running:
                    break

                # Run VAD
                is_speech, probability = self.vad.process(chunk)
                chunk.is_speech = is_speech
                chunk.speech_probability = probability

                if is_speech:
                    # Accumulate speech
                    self._accumulator.add_speech(chunk.data, chunk.timestamp)

                    # Emit VAD speech start event
                    if not self.vad.is_speaking:
                        await event_bus.emit(EventType.VAD_SPEECH_START, {})

                    # Check if we should transcribe (max duration reached)
                    if self._accumulator.must_transcribe():
                        segment = await self._transcribe_accumulated()
                        if segment:
                            yield segment

                else:
                    # Silence detected
                    if self.vad.is_speaking:
                        await event_bus.emit(EventType.VAD_SPEECH_END, {})

                    # Check if we have enough speech to transcribe
                    if self._accumulator.should_transcribe():
                        segment = await self._transcribe_accumulated()
                        if segment:
                            yield segment

        except Exception as e:
            logger.error("transcription_stream_error", error=str(e))
            await event_bus.emit(EventType.TRANSCRIPT_ERROR, {"error": str(e)})
            raise

    async def _transcribe_accumulated(self) -> TranscriptSegment | None:
        """Transcribe accumulated speech audio."""
        audio_result = self._accumulator.get_audio()
        if audio_result is None:
            return None

        audio, start_time = audio_result
        self._accumulator.clear()

        try:
            # Calculate time offset from session start
            start_offset = 0.0
            if self._session_start_time:
                start_offset = (start_time - self._session_start_time).total_seconds()

            # Perform transcription
            result = await self.backend.transcribe(
                audio,
                sample_rate=settings.sample_rate,
                language=self.language,
            )

            if not result.text.strip():
                return None

            # Avoid duplicate transcriptions
            if result.text.strip() == self._last_transcript:
                return None

            self._last_transcript = result.text.strip()

            # Create transcript segment
            segment = TranscriptSegment(
                text=result.text.strip(),
                status=TranscriptStatus.FINAL,
                timestamp=start_time,
                start_time=start_offset,
                end_time=start_offset + result.end_time,
                confidence=result.confidence,
                language=result.language,
            )

            # Emit event
            await event_bus.emit(
                EventType.TRANSCRIPT_FINAL,
                segment.to_dict(),
            )

            logger.debug(
                "transcription_complete",
                text=segment.text[:50],
                confidence=segment.confidence,
                language=segment.language,
            )

            return segment

        except Exception as e:
            logger.error("transcription_error", error=str(e))
            await event_bus.emit(EventType.TRANSCRIPT_ERROR, {"error": str(e)})
            return None

    async def transcribe_single(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
    ) -> TranscriptSegment | None:
        """Transcribe a single audio segment (for testing or manual processing)."""
        await self.start()

        result = await self.backend.transcribe(
            audio,
            sample_rate=sample_rate,
            language=self.language,
        )

        if not result.text.strip():
            return None

        segment = TranscriptSegment(
            text=result.text.strip(),
            status=TranscriptStatus.FINAL,
            timestamp=datetime.now(),
            start_time=result.start_time,
            end_time=result.end_time,
            confidence=result.confidence,
            language=result.language,
        )

        return segment
