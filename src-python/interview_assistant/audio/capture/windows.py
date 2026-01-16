"""Windows audio capture using WASAPI loopback."""

import asyncio
from collections import deque
from typing import AsyncIterator

import numpy as np
import structlog

from interview_assistant.audio.capture.base import AudioCaptureBase
from interview_assistant.models.audio import AudioChunk, AudioConfig

logger = structlog.get_logger()


class WindowsAudioCapture(AudioCaptureBase):
    """Audio capture using Windows WASAPI loopback."""

    def __init__(self, config: AudioConfig | None = None):
        super().__init__(config)
        self._audio_buffer: deque[np.ndarray] = deque(maxlen=100)
        self._buffer_ready = asyncio.Event()
        self._sd_stream = None

    async def get_available_sources(self) -> list[dict]:
        """Get list of available audio sources."""
        sources = []

        try:
            import sounddevice as sd

            devices = sd.query_devices()
            for i, device in enumerate(devices):
                # Check for loopback devices (system audio)
                if "loopback" in device["name"].lower():
                    sources.append({
                        "id": f"loopback_{i}",
                        "name": device["name"],
                        "type": "system",
                        "device_index": i,
                    })
                elif device["max_input_channels"] > 0:
                    sources.append({
                        "id": f"mic_{i}",
                        "name": device["name"],
                        "type": "microphone",
                        "device_index": i,
                    })
        except Exception as e:
            logger.warning("Failed to enumerate audio devices", error=str(e))

        return sources

    async def start_capture(self, source_id: str | None = None) -> None:
        """Start capturing audio."""
        if self._is_capturing:
            logger.warning("Audio capture already running")
            return

        import sounddevice as sd

        device_index = None
        if source_id:
            if source_id.startswith("loopback_") or source_id.startswith("mic_"):
                device_index = int(source_id.split("_")[1])

        def audio_callback(indata, frames, time, status):
            if status:
                logger.warning("Sounddevice status", status=str(status))

            audio_data = indata.copy()
            if audio_data.ndim > 1:
                audio_data = audio_data.mean(axis=1)

            self._audio_buffer.append(audio_data.astype(np.float32))
            self._buffer_ready.set()

        self._sd_stream = sd.InputStream(
            device=device_index,
            samplerate=self.config.sample_rate,
            channels=self.config.channels,
            dtype=np.float32,
            blocksize=self.config.chunk_samples,
            callback=audio_callback,
        )
        self._sd_stream.start()

        self._is_capturing = True
        logger.info("audio_capture_started", source=source_id)

    async def stop_capture(self) -> None:
        """Stop audio capture."""
        if not self._is_capturing:
            return

        if self._sd_stream:
            self._sd_stream.stop()
            self._sd_stream.close()
            self._sd_stream = None

        self._is_capturing = False
        self._audio_buffer.clear()
        logger.info("audio_capture_stopped")

    async def capture_stream(self) -> AsyncIterator[AudioChunk]:
        """Yield audio chunks as they become available."""
        while self._is_capturing:
            try:
                await asyncio.wait_for(self._buffer_ready.wait(), timeout=0.1)
            except asyncio.TimeoutError:
                continue

            self._buffer_ready.clear()

            while self._audio_buffer:
                audio_data = self._audio_buffer.popleft()
                chunk = self._create_chunk(audio_data)
                self._notify_callbacks(chunk)
                yield chunk
