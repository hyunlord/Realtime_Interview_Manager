"""Audio-related data models."""

from datetime import datetime

import numpy as np
from pydantic import BaseModel, ConfigDict


class AudioConfig(BaseModel):
    """Audio capture configuration."""

    sample_rate: int = 16000
    channels: int = 1
    dtype: str = "float32"
    chunk_duration_ms: int = 1000

    @property
    def chunk_samples(self) -> int:
        """Number of samples per chunk."""
        return int(self.sample_rate * self.chunk_duration_ms / 1000)


class AudioChunk(BaseModel):
    """A chunk of audio data with metadata."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    data: np.ndarray
    timestamp: datetime
    sample_rate: int
    is_speech: bool = False
    speech_probability: float = 0.0

    @property
    def duration_ms(self) -> float:
        """Duration of the audio chunk in milliseconds."""
        return len(self.data) / self.sample_rate * 1000
