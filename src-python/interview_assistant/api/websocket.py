"""WebSocket handlers for real-time communication."""

import asyncio
import json
from typing import Any

import structlog
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from interview_assistant.core.events import Event, EventType, event_bus

logger = structlog.get_logger()

ws_router = APIRouter()


class ConnectionManager:
    """Manages WebSocket connections."""

    def __init__(self):
        self.active_connections: list[WebSocket] = []
        self._event_subscriptions: list[EventType] = [
            EventType.TRANSCRIPT_PARTIAL,
            EventType.TRANSCRIPT_FINAL,
            EventType.LLM_SUGGESTION_START,
            EventType.LLM_SUGGESTION_CHUNK,
            EventType.LLM_SUGGESTION_COMPLETE,
            EventType.VAD_SPEECH_START,
            EventType.VAD_SPEECH_END,
            EventType.INTERVIEW_TYPE_DETECTED,
            EventType.AUDIO_CAPTURE_STARTED,
            EventType.AUDIO_CAPTURE_STOPPED,
            EventType.AUDIO_CAPTURE_ERROR,
        ]

    async def connect(self, websocket: WebSocket) -> None:
        """Accept a new WebSocket connection."""
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info("websocket_connected", total_connections=len(self.active_connections))

    def disconnect(self, websocket: WebSocket) -> None:
        """Remove a WebSocket connection."""
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        logger.info("websocket_disconnected", total_connections=len(self.active_connections))

    async def broadcast(self, message: dict[str, Any]) -> None:
        """Broadcast a message to all connected clients."""
        if not self.active_connections:
            return

        message_json = json.dumps(message, default=str)
        disconnected = []

        for connection in self.active_connections:
            try:
                await connection.send_text(message_json)
            except Exception as e:
                logger.warning("broadcast_failed", error=str(e))
                disconnected.append(connection)

        # Clean up disconnected clients
        for conn in disconnected:
            self.disconnect(conn)

    async def handle_event(self, event: Event) -> None:
        """Handle events from the event bus and broadcast to clients."""
        message = {
            "type": event.type.value,
            "data": event.data,
            "timestamp": event.timestamp.isoformat(),
            "id": event.id,
        }
        await self.broadcast(message)

    def setup_event_handlers(self) -> None:
        """Subscribe to relevant events."""
        for event_type in self._event_subscriptions:
            event_bus.subscribe(event_type, self.handle_event)


# Global connection manager
manager = ConnectionManager()


@ws_router.websocket("/stream")
async def websocket_endpoint(websocket: WebSocket):
    """Main WebSocket endpoint for real-time updates."""
    await manager.connect(websocket)

    # Setup event handlers on first connection
    if len(manager.active_connections) == 1:
        manager.setup_event_handlers()

    try:
        while True:
            # Receive messages from client
            data = await websocket.receive_text()
            message = json.loads(data)

            # Handle client commands
            await handle_client_message(message)

    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        logger.error("websocket_error", error=str(e))
        manager.disconnect(websocket)


async def handle_client_message(message: dict[str, Any]) -> None:
    """Process messages from WebSocket clients."""
    command = message.get("command")

    if command == "start_capture":
        await event_bus.emit(
            EventType.AUDIO_CAPTURE_STARTED,
            {"source": message.get("source", "system")},
        )
    elif command == "stop_capture":
        await event_bus.emit(EventType.AUDIO_CAPTURE_STOPPED, {})
    elif command == "set_interview_type":
        await event_bus.emit(
            EventType.INTERVIEW_TYPE_DETECTED,
            {"type": message.get("type", "unknown")},
        )
    else:
        logger.warning("unknown_command", command=command)
