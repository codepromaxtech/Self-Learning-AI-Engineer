import asyncio
from datetime import datetime
from typing import Any, Callable
from dataclasses import dataclass, field
import uuid


@dataclass
class Event:
    type: str
    data: dict[str, Any]
    source: str = "system"
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "type": self.type,
            "data": self.data,
            "source": self.source,
            "timestamp": self.timestamp,
        }


class EventBus:
    def __init__(self):
        self._subscribers: dict[str, list[Callable]] = {}
        self._queue: asyncio.Queue = asyncio.Queue()
        self._history: list[Event] = []
        self._max_history = 1000

    def subscribe(self, event_type: str, callback: Callable):
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        self._subscribers[event_type].append(callback)

    def subscribe_all(self, callback: Callable):
        self.subscribe("*", callback)

    async def publish(self, event: Event):
        self._history.append(event)
        if len(self._history) > self._max_history:
            self._history = self._history[-self._max_history:]
        await self._queue.put(event)

    async def emit(self, event_type: str, data: dict, source: str = "system"):
        event = Event(type=event_type, data=data, source=source)
        await self.publish(event)
        return event

    async def dispatch(self):
        while True:
            event = await self._queue.get()
            handlers = self._subscribers.get(event.type, []) + self._subscribers.get("*", [])
            for handler in handlers:
                try:
                    if asyncio.iscoroutinefunction(handler):
                        await handler(event)
                    else:
                        handler(event)
                except Exception as e:
                    print(f"[EventBus] Handler error for {event.type}: {e}")
            self._queue.task_done()

    def get_recent(self, n: int = 50, event_type: str | None = None) -> list[dict]:
        events = self._history if not event_type else [e for e in self._history if e.type == event_type]
        return [e.to_dict() for e in events[-n:]]


# Global event bus
bus = EventBus()
