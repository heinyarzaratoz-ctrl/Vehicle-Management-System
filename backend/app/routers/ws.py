from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status

from app.core.security import decode_token
from app.db.session import SessionLocal
from app.models.entities import Trip, User, UserRole
from app.realtime.connection_manager import connection_manager

router = APIRouter(tags=["websocket"])


@router.websocket("/trips/{trip_id}")
async def trip_tracking_socket(websocket: WebSocket, trip_id: int, token: str | None = None):
    if not _admin_can_track_trip(token, trip_id):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    channel = f"trip:{trip_id}"
    await connection_manager.connect(channel, websocket)
    try:
        await websocket.send_json({"type": "connected", "trip_id": trip_id})
        while True:
            message = await websocket.receive_json()
            if message.get("type") == "ping":
                await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        connection_manager.disconnect(channel, websocket)


def _admin_can_track_trip(token: str | None, trip_id: int) -> bool:
    user_id = decode_token(token or "")
    if not user_id:
        return False

    try:
        parsed_user_id = int(user_id)
    except ValueError:
        return False

    with SessionLocal() as db:
        user = db.query(User).filter(User.id == parsed_user_id).first()
        if not user or not user.is_active or user.role != UserRole.admin:
            return False
        return db.query(Trip.id).filter(Trip.id == trip_id).first() is not None
