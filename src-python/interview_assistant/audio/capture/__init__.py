"""Audio capture backends."""

import platform
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from interview_assistant.audio.capture.base import AudioCaptureBase


def get_audio_capture() -> "AudioCaptureBase":
    """Get the appropriate audio capture backend for the current platform."""
    system = platform.system()

    if system == "Darwin":
        from interview_assistant.audio.capture.macos import MacOSAudioCapture

        return MacOSAudioCapture()
    elif system == "Windows":
        from interview_assistant.audio.capture.windows import WindowsAudioCapture

        return WindowsAudioCapture()
    else:
        raise RuntimeError(f"Unsupported platform: {system}")
