"""WebSocket live token events."""

from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter(tags=["ws"])

_connections: list[WebSocket] = []


@router.websocket("/ws/live")
async def live_ws(websocket: WebSocket):
    await websocket.accept()
    _connections.append(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            event = json.loads(data)
            event["timestamp"] = datetime.now(timezone.utc).isoformat()
            for conn in list(_connections):
                try:
                    await conn.send_json(event)
                except Exception:
                    _connections.remove(conn)
    except WebSocketDisconnect:
        if websocket in _connections:
            _connections.remove(websocket)


async def broadcast_event(event: dict) -> None:
    for conn in list(_connections):
        try:
            await conn.send_json(event)
        except Exception:
            _connections.remove(conn)
