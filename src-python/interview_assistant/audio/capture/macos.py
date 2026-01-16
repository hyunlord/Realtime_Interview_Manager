"""macOS audio capture using ScreenCaptureKit."""

import asyncio
from collections import deque
from datetime import datetime
from typing import AsyncIterator

import numpy as np
import structlog

from interview_assistant.audio.capture.base import AudioCaptureBase
from interview_assistant.models.audio import AudioChunk, AudioConfig

logger = structlog.get_logger()

# Check if we're on macOS and ScreenCaptureKit is available
try:
    import objc
    from AVFoundation import (
        AVAudioFormat,
        AVAudioPCMBuffer,
    )
    from Foundation import NSObject
    from ScreenCaptureKit import (
        SCContentFilter,
        SCShareableContent,
        SCStream,
        SCStreamConfiguration,
        SCStreamOutputType,
    )

    SCREENCAPTUREKIT_AVAILABLE = True
except ImportError:
    SCREENCAPTUREKIT_AVAILABLE = False
    logger.warning("ScreenCaptureKit not available, using fallback")


class MacOSAudioCapture(AudioCaptureBase):
    """Audio capture using macOS ScreenCaptureKit (macOS 13+)."""

    def __init__(self, config: AudioConfig | None = None):
        super().__init__(config)
        self._stream = None
        self._audio_buffer: deque[np.ndarray] = deque(maxlen=100)
        self._capture_task: asyncio.Task | None = None
        self._buffer_ready = asyncio.Event()

        if not SCREENCAPTUREKIT_AVAILABLE:
            logger.warning(
                "ScreenCaptureKit not available. "
                "Using sounddevice fallback for microphone input."
            )

    async def get_available_sources(self) -> list[dict]:
        """Get list of available audio sources."""
        sources = []

        # System audio (via ScreenCaptureKit)
        if SCREENCAPTUREKIT_AVAILABLE:
            sources.append({
                "id": "system_audio",
                "name": "System Audio (ScreenCaptureKit)",
                "type": "system",
            })

        # Microphone sources (via sounddevice)
        try:
            import sounddevice as sd

            devices = sd.query_devices()
            for i, device in enumerate(devices):
                if device["max_input_channels"] > 0:
                    sources.append({
                        "id": f"mic_{i}",
                        "name": device["name"],
                        "type": "microphone",
                        "device_index": i,
                    })
        except Exception as e:
            logger.warning("Failed to enumerate microphone devices", error=str(e))

        return sources

    async def start_capture(self, source_id: str | None = None) -> None:
        """Start capturing audio."""
        if self._is_capturing:
            logger.warning("Audio capture already running")
            return

        source_id = source_id or "system_audio"

        if source_id == "system_audio" and SCREENCAPTUREKIT_AVAILABLE:
            await self._start_screencapturekit()
        elif source_id.startswith("mic_"):
            device_index = int(source_id.split("_")[1])
            await self._start_microphone(device_index)
        else:
            # Fallback to default microphone
            await self._start_microphone(None)

        self._is_capturing = True
        logger.info("audio_capture_started", source=source_id)

    async def _start_screencapturekit(self) -> None:
        """Start system audio capture using ScreenCaptureKit."""
        # Get shareable content
        content = await self._get_shareable_content()
        if not content:
            raise RuntimeError("Failed to get shareable content")

        # Create stream configuration
        config = SCStreamConfiguration.alloc().init()
        config.setCapturesAudio_(True)
        config.setExcludesCurrentProcessAudio_(False)
        config.setSampleRate_(self.config.sample_rate)
        config.setChannelCount_(self.config.channels)

        # Don't capture video to save resources
        config.setWidth_(1)
        config.setHeight_(1)
        config.setShowsCursor_(False)

        # Create content filter for entire display
        displays = content.displays()
        if not displays or len(displays) == 0:
            raise RuntimeError("No displays found")

        display = displays[0]
        filter = SCContentFilter.alloc().initWithDisplay_excludingWindows_(
            display, []
        )

        # Create and configure stream
        self._stream = SCStream.alloc().initWithFilter_configuration_delegate_(
            filter, config, None
        )

        # Create output handler
        output_handler = _AudioStreamOutput.alloc().init()
        output_handler.set_callback(self._handle_audio_buffer)

        # Add stream output
        error = None
        self._stream.addStreamOutput_type_sampleHandlerQueue_error_(
            output_handler,
            SCStreamOutputType.Audio,
            None,  # Use default queue
            error,
        )

        # Start capture
        await self._start_stream()

    async def _get_shareable_content(self):
        """Get shareable content asynchronously."""
        loop = asyncio.get_event_loop()
        future = loop.create_future()

        def completion_handler(content, error):
            if error:
                loop.call_soon_threadsafe(
                    future.set_exception,
                    RuntimeError(f"Failed to get content: {error}"),
                )
            else:
                loop.call_soon_threadsafe(future.set_result, content)

        SCShareableContent.getShareableContentWithCompletionHandler_(
            completion_handler
        )

        return await future

    async def _start_stream(self) -> None:
        """Start the SCStream asynchronously."""
        loop = asyncio.get_event_loop()
        future = loop.create_future()

        def completion_handler(error):
            if error:
                loop.call_soon_threadsafe(
                    future.set_exception,
                    RuntimeError(f"Failed to start stream: {error}"),
                )
            else:
                loop.call_soon_threadsafe(future.set_result, None)

        self._stream.startCaptureWithCompletionHandler_(completion_handler)

        await future

    async def _start_microphone(self, device_index: int | None) -> None:
        """Start microphone capture using sounddevice."""
        import sounddevice as sd

        def audio_callback(indata, frames, time, status):
            if status:
                logger.warning("Sounddevice status", status=str(status))

            # Convert to float32 and mono if needed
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

    def _handle_audio_buffer(self, audio_data: np.ndarray) -> None:
        """Handle audio data from ScreenCaptureKit."""
        self._audio_buffer.append(audio_data)
        self._buffer_ready.set()

    async def stop_capture(self) -> None:
        """Stop audio capture."""
        if not self._is_capturing:
            return

        if self._stream:
            loop = asyncio.get_event_loop()
            future = loop.create_future()

            def completion_handler(error):
                loop.call_soon_threadsafe(future.set_result, None)

            self._stream.stopCaptureWithCompletionHandler_(completion_handler)
            await future
            self._stream = None

        if hasattr(self, "_sd_stream") and self._sd_stream:
            self._sd_stream.stop()
            self._sd_stream.close()
            self._sd_stream = None

        self._is_capturing = False
        self._audio_buffer.clear()
        logger.info("audio_capture_stopped")

    async def capture_stream(self) -> AsyncIterator[AudioChunk]:
        """Yield audio chunks as they become available."""
        while self._is_capturing:
            # Wait for audio data
            try:
                await asyncio.wait_for(self._buffer_ready.wait(), timeout=0.1)
            except asyncio.TimeoutError:
                continue

            self._buffer_ready.clear()

            # Process all available buffers
            while self._audio_buffer:
                audio_data = self._audio_buffer.popleft()
                chunk = self._create_chunk(audio_data)
                self._notify_callbacks(chunk)
                yield chunk


if SCREENCAPTUREKIT_AVAILABLE:
    class _AudioStreamOutput(NSObject):
        """Objective-C class to handle SCStream audio output."""

        def init(self):
            self = objc.super(_AudioStreamOutput, self).init()
            if self is None:
                return None
            self._callback = None
            return self

        def set_callback(self, callback):
            self._callback = callback

        def stream_didOutputSampleBuffer_ofType_(
            self, stream, sampleBuffer, outputType
        ):
            """Called when audio samples are available."""
            if outputType != SCStreamOutputType.Audio:
                return

            if self._callback is None:
                return

            try:
                # Extract audio data from CMSampleBuffer
                # This is a simplified version - real implementation needs
                # proper CoreMedia buffer handling
                import CoreMedia

                block_buffer = CoreMedia.CMSampleBufferGetDataBuffer(sampleBuffer)
                if block_buffer:
                    # Get the audio data
                    length = CoreMedia.CMBlockBufferGetDataLength(block_buffer)
                    data = CoreMedia.CMBlockBufferGetDataPointer(
                        block_buffer, 0, None, None
                    )

                    if data:
                        # Convert to numpy array
                        audio_array = np.frombuffer(
                            data[:length], dtype=np.float32
                        ).copy()
                        self._callback(audio_array)

            except Exception as e:
                logger.error("Failed to process audio buffer", error=str(e))
