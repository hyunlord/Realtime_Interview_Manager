"""Base class for STT backends."""

from abc import ABC, abstractmethod
from dataclasses import dataclass

import numpy as np


@dataclass
class TranscriptionResult:
    """Result of a transcription operation."""

    text: str
    language: str | None = None
    confidence: float = 0.0
    start_time: float = 0.0
    end_time: float = 0.0
    words: list[dict] | None = None  # Word-level timestamps if available


class STTBackendBase(ABC):
    """Abstract base class for STT backends."""

    @abstractmethod
    async def transcribe(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
        language: str | None = None,
    ) -> TranscriptionResult:
        """
        Transcribe audio to text.

        Args:
            audio: Audio data as numpy array (float32, mono)
            sample_rate: Audio sample rate
            language: Language code (e.g., 'en', 'ko') or None for auto-detect

        Returns:
            TranscriptionResult with text and metadata
        """
        pass

    @abstractmethod
    async def transcribe_streaming(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
        language: str | None = None,
        is_final: bool = False,
    ) -> TranscriptionResult:
        """
        Transcribe audio with streaming support (partial results).

        Args:
            audio: Audio data as numpy array
            sample_rate: Audio sample rate
            language: Language code or None for auto-detect
            is_final: Whether this is the final chunk of the utterance

        Returns:
            TranscriptionResult (partial or final)
        """
        pass

    @abstractmethod
    def get_supported_languages(self) -> list[str]:
        """Get list of supported language codes."""
        pass

    @abstractmethod
    async def load_model(self) -> None:
        """Load the model (if not already loaded)."""
        pass

    @abstractmethod
    async def unload_model(self) -> None:
        """Unload the model to free resources."""
        pass
