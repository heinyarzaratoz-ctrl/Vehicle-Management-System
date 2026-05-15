from collections import defaultdict

from fastapi import WebSocket


class ConnectionManager:
    """Tracks websocket subscribers by channel for best-effort live updates."""

    def __init__(self) -> None:
        self._channels: dict[str, set[WebSocket]] = defaultdict(set)

    async def connect(self, channel: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self._channels[channel].add(websocket)

    def disconnect(self, channel: str, websocket: WebSocket) -> None:
        self._channels[channel].discard(websocket)
        if not self._channels[channel]:
            del self._channels[channel]

    async def broadcast_json(self, channel: str, payload: dict) -> None:
        # Websocket delivery is best-effort. Clients must refetch trip detail
        # after reconnect because live location events are not guaranteed.
        stale_connections: list[WebSocket] = []
        for websocket in list(self._channels.get(channel, set())):
            try:
                await websocket.send_json(payload)
            except RuntimeError:
                stale_connections.append(websocket)

        for websocket in stale_connections:
            self.disconnect(channel, websocket)


connection_manager = ConnectionManager()

