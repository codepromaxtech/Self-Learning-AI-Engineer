import asyncio
import json
from fastapi import WebSocket
from core.events import bus, Event


class ConnectionManager:
    def __init__(self):
        self._connections: list[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self._connections.append(ws)

    def disconnect(self, ws: WebSocket):
        if ws in self._connections:
            self._connections.remove(ws)

    async def broadcast(self, message: dict):
        dead = []
        for ws in self._connections:
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)

    @property
    def count(self) -> int:
        return len(self._connections)


ws_manager = ConnectionManager()


async def forward_events_to_ws():
    """Subscribes to the global event bus and forwards all events to WebSocket clients."""
    async def handler(event: Event):
        await ws_manager.broadcast({
            "type": "event",
            "payload": event.to_dict(),
        })

    bus.subscribe_all(handler)
    await bus.dispatch()
