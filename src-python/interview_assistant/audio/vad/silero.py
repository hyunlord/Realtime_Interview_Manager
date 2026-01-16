"""Silero VAD integration for voice activity detection."""

from collections import deque
from datetime import datetime

import numpy as np
import structlog
import torch

from interview_assistant.models.audio import AudioChunk

logger = structlog.get_logger()


class SileroVAD:
    """Voice Activity Detection using Silero VAD model."""

    def __init__(
        self,
        threshold: float = 0.5,
        sample_rate: int = 16000,
        min_speech_duration_ms: int = 250,
        min_silence_duration_ms: int = 300,
    ):
        self.threshold = threshold
        self.sample_rate = sample_rate
        self.min_speech_duration_ms = min_speech_duration_ms
        self.min_silence_duration_ms = min_silence_duration_ms

        # Load Silero VAD model
        self._model = None
        self._model_loaded = False

        # State tracking
        self._is_speaking = False
        self._speech_start_time: datetime | None = None
        self._silence_start_time: datetime | None = None
        self._speech_buffer: deque[np.ndarray] = deque()
        self._probabilities: deque[float] = deque(maxlen=10)

    def _load_model(self) -> None:
        """Load the Silero VAD model lazily."""
        if self._model_loaded:
            return

        logger.info("loading_silero_vad_model")

        # Load model from torch hub
        self._model, utils = torch.hub.load(
            repo_or_dir="snakers4/silero-vad",
            model="silero_vad",
            force_reload=False,
            onnx=False,
        )

        # Get utility functions
        (
            self._get_speech_timestamps,
            self._save_audio,
            self._read_audio,
            self._VADIterator,
            self._collect_chunks,
        ) = utils

        self._model_loaded = True
        logger.info("silero_vad_model_loaded")

    def process(self, audio_chunk: AudioChunk) -> tuple[bool, float]:
        """
        Process an audio chunk and detect voice activity.

        Returns:
            Tuple of (is_speech, speech_probability)
        """
        self._load_model()

        # Ensure audio is in the right format
        audio_data = audio_chunk.data
        if audio_data.dtype != np.float32:
            audio_data = audio_data.astype(np.float32)

        # Normalize if needed
        if np.abs(audio_data).max() > 1.0:
            audio_data = audio_data / 32768.0

        # Convert to tensor
        audio_tensor = torch.from_numpy(audio_data)

        # Run VAD model
        with torch.no_grad():
            speech_prob = self._model(audio_tensor, self.sample_rate).item()

        self._probabilities.append(speech_prob)

        # Use smoothed probability
        smoothed_prob = sum(self._probabilities) / len(self._probabilities)
        is_speech = smoothed_prob > self.threshold

        # Update state
        self._update_speech_state(is_speech, audio_chunk)

        return is_speech, smoothed_prob

    def _update_speech_state(self, is_speech: bool, audio_chunk: AudioChunk) -> None:
        """Update internal speech state tracking."""
        current_time = audio_chunk.timestamp

        if is_speech:
            self._silence_start_time = None

            if not self._is_speaking:
                # Start of speech
                self._speech_start_time = current_time
                self._is_speaking = True
                self._speech_buffer.clear()
                logger.debug("speech_started")

            # Add to speech buffer
            self._speech_buffer.append(audio_chunk.data)

        else:  # Silence
            if self._is_speaking:
                if self._silence_start_time is None:
                    self._silence_start_time = current_time
                else:
                    # Check if silence duration exceeds threshold
                    silence_duration = (
                        current_time - self._silence_start_time
                    ).total_seconds() * 1000

                    if silence_duration >= self.min_silence_duration_ms:
                        # End of speech
                        self._is_speaking = False
                        logger.debug(
                            "speech_ended",
                            duration_ms=self._get_speech_duration_ms(),
                        )

    def _get_speech_duration_ms(self) -> float:
        """Get the duration of the current speech segment."""
        if self._speech_start_time is None:
            return 0.0

        end_time = self._silence_start_time or datetime.now()
        return (end_time - self._speech_start_time).total_seconds() * 1000

    def get_speech_buffer(self) -> np.ndarray | None:
        """Get the accumulated speech audio buffer."""
        if not self._speech_buffer:
            return None
        return np.concatenate(list(self._speech_buffer))

    def clear_speech_buffer(self) -> None:
        """Clear the speech buffer."""
        self._speech_buffer.clear()

    @property
    def is_speaking(self) -> bool:
        """Check if speech is currently detected."""
        return self._is_speaking

    def reset(self) -> None:
        """Reset VAD state."""
        self._is_speaking = False
        self._speech_start_time = None
        self._silence_start_time = None
        self._speech_buffer.clear()
        self._probabilities.clear()
