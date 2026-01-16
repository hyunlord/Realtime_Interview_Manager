"""Audio buffer management for streaming processing."""

from collections import deque
from datetime import datetime

import numpy as np

from interview_assistant.models.audio import AudioChunk


class AudioRingBuffer:
    """Ring buffer for audio data with overlap support."""

    def __init__(
        self,
        max_duration_seconds: float = 30.0,
        sample_rate: int = 16000,
        overlap_duration_ms: int = 200,
    ):
        self.max_duration_seconds = max_duration_seconds
        self.sample_rate = sample_rate
        self.overlap_duration_ms = overlap_duration_ms

        self._max_samples = int(max_duration_seconds * sample_rate)
        self._overlap_samples = int(overlap_duration_ms * sample_rate / 1000)

        self._buffer: deque[np.ndarray] = deque()
        self._total_samples = 0
        self._timestamps: deque[datetime] = deque()

    def add(self, chunk: AudioChunk) -> None:
        """Add an audio chunk to the buffer."""
        self._buffer.append(chunk.data)
        self._timestamps.append(chunk.timestamp)
        self._total_samples += len(chunk.data)

        # Remove old data if buffer exceeds max size
        while self._total_samples > self._max_samples and len(self._buffer) > 1:
            removed = self._buffer.popleft()
            self._timestamps.popleft()
            self._total_samples -= len(removed)

    def get_audio(self, duration_seconds: float | None = None) -> np.ndarray | None:
        """Get audio data from the buffer."""
        if not self._buffer:
            return None

        if duration_seconds is None:
            return np.concatenate(list(self._buffer))

        samples_needed = int(duration_seconds * self.sample_rate)

        # Collect samples from the end of the buffer
        collected_samples = 0
        chunks_to_concat = []

        for chunk in reversed(self._buffer):
            chunks_to_concat.insert(0, chunk)
            collected_samples += len(chunk)
            if collected_samples >= samples_needed:
                break

        if not chunks_to_concat:
            return None

        audio = np.concatenate(chunks_to_concat)

        # Trim to exact duration
        if len(audio) > samples_needed:
            audio = audio[-samples_needed:]

        return audio

    def get_with_overlap(self, duration_seconds: float) -> np.ndarray | None:
        """Get audio with overlap from previous chunk for context."""
        samples_needed = int(duration_seconds * self.sample_rate) + self._overlap_samples
        audio = self.get_audio(samples_needed / self.sample_rate)
        return audio

    def clear(self) -> None:
        """Clear the buffer."""
        self._buffer.clear()
        self._timestamps.clear()
        self._total_samples = 0

    @property
    def duration_seconds(self) -> float:
        """Get the current duration of audio in the buffer."""
        return self._total_samples / self.sample_rate

    @property
    def is_empty(self) -> bool:
        """Check if the buffer is empty."""
        return len(self._buffer) == 0


class SpeechAccumulator:
    """Accumulates speech segments for transcription."""

    def __init__(
        self,
        min_speech_duration_ms: int = 500,
        max_speech_duration_ms: int = 30000,
        sample_rate: int = 16000,
    ):
        self.min_speech_duration_ms = min_speech_duration_ms
        self.max_speech_duration_ms = max_speech_duration_ms
        self.sample_rate = sample_rate

        self._segments: list[np.ndarray] = []
        self._total_samples = 0
        self._start_time: datetime | None = None

    def add_speech(self, audio_data: np.ndarray, timestamp: datetime) -> None:
        """Add a speech segment."""
        if self._start_time is None:
            self._start_time = timestamp

        self._segments.append(audio_data)
        self._total_samples += len(audio_data)

    @property
    def duration_ms(self) -> float:
        """Get the current duration in milliseconds."""
        return self._total_samples / self.sample_rate * 1000

    def should_transcribe(self) -> bool:
        """Check if we have enough speech to transcribe."""
        return self.duration_ms >= self.min_speech_duration_ms

    def must_transcribe(self) -> bool:
        """Check if we must transcribe due to max duration."""
        return self.duration_ms >= self.max_speech_duration_ms

    def get_audio(self) -> tuple[np.ndarray, datetime] | None:
        """Get accumulated audio for transcription."""
        if not self._segments:
            return None

        audio = np.concatenate(self._segments)
        start_time = self._start_time

        return audio, start_time

    def clear(self) -> None:
        """Clear accumulated speech."""
        self._segments.clear()
        self._total_samples = 0
        self._start_time = None

    @property
    def is_empty(self) -> bool:
        """Check if there's no accumulated speech."""
        return len(self._segments) == 0
