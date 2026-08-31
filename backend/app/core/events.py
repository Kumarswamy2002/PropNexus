import asyncio
import logging
from typing import Callable, Dict, List, Any

logger = logging.getLogger("PropNexusEvents")

class EventBus:
    """In-process asynchronous event bus for PropNexus domain events and workflow triggers."""
    def __init__(self):
        self._subscribers: Dict[str, List[Callable]] = {}

    def subscribe(self, event_type: str, handler: Callable):
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        self._subscribers[event_type].append(handler)
        logger.info(f"Subscribed handler {handler.__name__} to {event_type}")

    async def publish(self, event_type: str, payload: Dict[str, Any]):
        logger.info(f"[EVENT EMITTED] {event_type} - Payload keys: {list(payload.keys())}")
        if event_type in self._subscribers:
            for handler in self._subscribers[event_type]:
                try:
                    if asyncio.iscoroutinefunction(handler):
                        await handler(payload)
                    else:
                        handler(payload)
                except Exception as e:
                    logger.error(f"Error executing event handler for {event_type}: {e}", exc_info=True)

event_bus = EventBus()
