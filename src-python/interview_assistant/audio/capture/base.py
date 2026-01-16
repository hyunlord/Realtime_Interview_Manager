"""Base class for audio capture backends."""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import AsyncIterator, Callable

import numpy as np

from interview_assistant.models.audio import AudioChunk, AudioConfig


class AudioCaptureBase(ABC):
    """Abstract base class for audio capture."""

    def __init__(self, config: AudioConfig | None = None):
        self.config = config or AudioConfig()
        self._is_capturing = False
        self._callbacks: list[Callable[[AudioChunk], None]] = []

    @property
    def is_capturing(self) -> bool:
        """Check if audio capture is active."""
        return self._is_capturing

    @abstractmethod
    async def get_available_sources(self) -> list[dict]:
        """Get list of available audio sources."""
        pass

    @abstractmethod
    async def start_capture(self, source_id: str | None = None) -> None:
        """Start capturing audio from the specified source."""
        pass

    @abstractmethod
    async def stop_capture(self) -> None:
        """Stop audio capture."""
        pass

    @abstractmethod
    async def capture_stream(self) -> AsyncIterator[AudioChunk]:
        """Yield audio chunks as they become available."""
        pass

    def add_callback(self, callback: Callable[[AudioChunk], None]) -> None:
        """Add a callback for audio chunks."""
        self._callbacks.append(callback)

    def remove_callback(self, callback: Callable[[AudioChunk], None]) -> None:
        """Remove a callback."""
        if callback in self._callbacks:
            self._callbacks.remove(callback)

    def _notify_callbacks(self, chunk: AudioChunk) -> None:
        """Notify all callbacks of a new audio chunk."""
        for callback in self._callbacks:
            try:
                callback(chunk)
            except Exception:
                pass  # Don't let callback errors stop capture

    def _create_chunk(
        self,
        data: np.ndarray,
        is_speech: bool = False,
        speech_probability: float = 0.0,
    ) -> AudioChunk:
        """Create an AudioChunk from raw data."""
        return AudioChunk(
            data=data,
            timestamp=datetime.now(),
            sample_rate=self.config.sample_rate,
            is_speech=is_speech,
            speech_probability=speech_probability,
        )
