"""faster-whisper STT backend implementation."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
from typing import Literal

import numpy as np
import structlog

from interview_assistant.core.config import settings
from interview_assistant.stt.backends.base import STTBackendBase, TranscriptionResult

logger = structlog.get_logger()


class FasterWhisperBackend(STTBackendBase):
    """Speech-to-text using faster-whisper (CTranslate2 optimized)."""

    SUPPORTED_MODELS = ["tiny", "base", "small", "medium", "large-v3"]

    def __init__(
        self,
        model_size: str = "base",
        device: Literal["auto", "cpu", "cuda", "mps"] = "auto",
        compute_type: Literal["auto", "int8", "float16", "float32"] = "auto",
    ):
        self.model_size = model_size
        self.device = device
        self.compute_type = compute_type

        self._model = None
        self._executor = ThreadPoolExecutor(max_workers=2)
        self._streaming_buffer: list[np.ndarray] = []

    async def load_model(self) -> None:
        """Load the faster-whisper model."""
        if self._model is not None:
            return

        logger.info(
            "loading_faster_whisper_model",
            model_size=self.model_size,
            device=self.device,
        )

        # Run model loading in thread pool to avoid blocking
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(self._executor, self._load_model_sync)

        logger.info("faster_whisper_model_loaded")

    def _load_model_sync(self) -> None:
        """Synchronous model loading."""
        from faster_whisper import WhisperModel

        # Determine device
        device = self.device
        if device == "auto":
            import torch

            if torch.cuda.is_available():
                device = "cuda"
            elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
                # Note: faster-whisper doesn't directly support MPS
                # Fall back to CPU but can use optimized compute types
                device = "cpu"
            else:
                device = "cpu"

        # Determine compute type
        compute_type = self.compute_type
        if compute_type == "auto":
            if device == "cuda":
                compute_type = "float16"
            else:
                compute_type = "int8"  # Fastest for CPU

        logger.debug(
            "model_configuration",
            device=device,
            compute_type=compute_type,
        )

        self._model = WhisperModel(
            self.model_size,
            device=device,
            compute_type=compute_type,
            download_root=str(settings.models_dir),
        )

    async def unload_model(self) -> None:
        """Unload the model to free resources."""
        if self._model is not None:
            del self._model
            self._model = None
            logger.info("faster_whisper_model_unloaded")

    async def transcribe(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
        language: str | None = None,
    ) -> TranscriptionResult:
        """Transcribe audio to text."""
        await self.load_model()

        # Ensure audio is float32
        if audio.dtype != np.float32:
            audio = audio.astype(np.float32)

        # Normalize if needed
        if np.abs(audio).max() > 1.0:
            audio = audio / 32768.0

        # Run transcription in thread pool
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            self._executor,
            lambda: self._transcribe_sync(audio, sample_rate, language),
        )

        return result

    def _transcribe_sync(
        self,
        audio: np.ndarray,
        sample_rate: int,
        language: str | None,
    ) -> TranscriptionResult:
        """Synchronous transcription."""
        segments, info = self._model.transcribe(
            audio,
            language=language,
            beam_size=5,
            best_of=5,
            vad_filter=True,
            vad_parameters=dict(
                min_silence_duration_ms=300,
                speech_pad_ms=200,
            ),
            word_timestamps=True,
        )

        # Collect all segments
        text_parts = []
        words = []
        total_start = float("inf")
        total_end = 0.0

        for segment in segments:
            text_parts.append(segment.text)
            total_start = min(total_start, segment.start)
            total_end = max(total_end, segment.end)

            if segment.words:
                for word in segment.words:
                    words.append({
                        "word": word.word,
                        "start": word.start,
                        "end": word.end,
                        "probability": word.probability,
                    })

        text = " ".join(text_parts).strip()

        # Calculate average confidence from word probabilities
        confidence = 0.0
        if words:
            confidence = sum(w["probability"] for w in words) / len(words)

        return TranscriptionResult(
            text=text,
            language=info.language,
            confidence=confidence,
            start_time=total_start if total_start != float("inf") else 0.0,
            end_time=total_end,
            words=words if words else None,
        )

    async def transcribe_streaming(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
        language: str | None = None,
        is_final: bool = False,
    ) -> TranscriptionResult:
        """
        Transcribe with streaming support.

        For faster-whisper, we accumulate audio and transcribe on speech boundaries.
        """
        self._streaming_buffer.append(audio)

        if is_final or len(self._streaming_buffer) >= 10:  # ~10 seconds
            # Concatenate all buffered audio
            full_audio = np.concatenate(self._streaming_buffer)
            self._streaming_buffer.clear()

            return await self.transcribe(full_audio, sample_rate, language)

        # Return partial result with accumulated audio so far
        if len(self._streaming_buffer) >= 3:  # ~3 seconds
            partial_audio = np.concatenate(self._streaming_buffer)
            result = await self.transcribe(partial_audio, sample_rate, language)
            # Mark as partial by setting confidence lower
            result.confidence *= 0.8
            return result

        # Not enough audio yet
        return TranscriptionResult(text="", language=language)

    def get_supported_languages(self) -> list[str]:
        """Get list of supported language codes."""
        # Whisper supports 99 languages
        return [
            "en", "ko", "zh", "ja", "es", "fr", "de", "it", "pt", "ru",
            "ar", "hi", "bn", "vi", "th", "id", "ms", "tl", "tr", "pl",
            "uk", "nl", "sv", "da", "no", "fi", "cs", "sk", "hu", "ro",
            "bg", "hr", "sr", "sl", "et", "lv", "lt", "he", "fa", "ur",
            # ... and more
        ]

    def clear_streaming_buffer(self) -> None:
        """Clear the streaming buffer."""
        self._streaming_buffer.clear()
