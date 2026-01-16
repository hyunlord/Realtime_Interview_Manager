"""Event bus for inter-module communication."""

import asyncio
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Coroutine
from uuid import uuid4

import structlog

logger = structlog.get_logger()


class EventType(Enum):
    """Event types for the application."""

    # Audio events
    AUDIO_CHUNK_READY = "audio.chunk_ready"
    AUDIO_CAPTURE_STARTED = "audio.capture_started"
    AUDIO_CAPTURE_STOPPED = "audio.capture_stopped"
    AUDIO_CAPTURE_ERROR = "audio.capture_error"

    # VAD events
    VAD_SPEECH_START = "vad.speech_start"
    VAD_SPEECH_END = "vad.speech_end"

    # Transcription events
    TRANSCRIPT_PARTIAL = "transcript.partial"
    TRANSCRIPT_FINAL = "transcript.final"
    TRANSCRIPT_ERROR = "transcript.error"

    # LLM events
    LLM_SUGGESTION_START = "llm.suggestion_start"
    LLM_SUGGESTION_CHUNK = "llm.suggestion_chunk"
    LLM_SUGGESTION_COMPLETE = "llm.suggestion_complete"
    LLM_SUGGESTION_ERROR = "llm.suggestion_error"

    # Session events
    SESSION_STARTED = "session.started"
    SESSION_ENDED = "session.ended"
    INTERVIEW_TYPE_DETECTED = "session.interview_type_detected"


@dataclass
class Event:
    """Event container with metadata."""

    type: EventType
    data: dict[str, Any]
    timestamp: datetime = field(default_factory=datetime.now)
    id: str = field(default_factory=lambda: str(uuid4()))


EventHandler = Callable[[Event], Coroutine[Any, Any, None]]


class EventBus:
    """Async event bus for publish/subscribe pattern."""

    def __init__(self):
        self._handlers: dict[EventType, list[EventHandler]] = defaultdict(list)
        self._queue: asyncio.Queue[Event] = asyncio.Queue()
        self._running = False
        self._processor_task: asyncio.Task | None = None

    def subscribe(self, event_type: EventType, handler: EventHandler) -> None:
        """Subscribe a handler to an event type."""
        self._handlers[event_type].append(handler)
        logger.debug("handler_subscribed", event_type=event_type.value)

    def unsubscribe(self, event_type: EventType, handler: EventHandler) -> None:
        """Unsubscribe a handler from an event type."""
        if handler in self._handlers[event_type]:
            self._handlers[event_type].remove(handler)
            logger.debug("handler_unsubscribed", event_type=event_type.value)

    async def publish(self, event: Event) -> None:
        """Publish an event to all subscribed handlers."""
        await self._queue.put(event)

    async def emit(self, event_type: EventType, data: dict[str, Any] | None = None) -> None:
        """Convenience method to create and publish an event."""
        event = Event(type=event_type, data=data or {})
        await self.publish(event)

    async def _process_events(self) -> None:
        """Process events from the queue."""
        while self._running:
            try:
                event = await asyncio.wait_for(self._queue.get(), timeout=0.1)
                handlers = self._handlers.get(event.type, [])

                for handler in handlers:
                    try:
                        await handler(event)
                    except Exception as e:
                        logger.error(
                            "handler_error",
                            event_type=event.type.value,
                            error=str(e),
                        )

                self._queue.task_done()
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.error("event_processing_error", error=str(e))

    async def start(self) -> None:
        """Start the event processor."""
        self._running = True
        self._processor_task = asyncio.create_task(self._process_events())
        logger.info("event_bus_started")

    async def stop(self) -> None:
        """Stop the event processor."""
        self._running = False
        if self._processor_task:
            self._processor_task.cancel()
            try:
                await self._processor_task
            except asyncio.CancelledError:
                pass
        logger.info("event_bus_stopped")


# Global event bus instance
event_bus = EventBus()
