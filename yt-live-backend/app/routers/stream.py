import json
import time
import logging
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect, HTTPException
from app.deps import require_auth
from app.schemas import StreamStatus, StreamSettings
from app.services.stream_engine import stream_engine
from app.services.broadcast import manager
from app.config import settings

router = APIRouter(tags=["stream"])
logger = logging.getLogger(__name__)


@router.post("/start", dependencies=[Depends(require_auth)])
async def start_stream():
    await stream_engine.start()
    return {"message": "Stream starting", "state": stream_engine.state}


@router.post("/stop", dependencies=[Depends(require_auth)])
async def stop_stream():
    await stream_engine.stop()
    return {"message": "Stream stopped", "state": stream_engine.state}


@router.post("/restart", dependencies=[Depends(require_auth)])
async def restart_stream():
    await stream_engine.restart()
    return {"message": "Stream restarting", "state": stream_engine.state}


@router.get("/status", response_model=StreamStatus)
async def get_status(_: dict = Depends(require_auth)):
    # get_status() returns a plain dict — pass it directly to the schema
    return stream_engine.get_status()


@router.patch("/settings", dependencies=[Depends(require_auth)])
async def update_stream_settings(body: StreamSettings):
    """Update stream key or encoding settings at runtime."""
    if body.stream_key is not None:
        settings.STREAM_KEY = body.stream_key
    if body.video_bitrate is not None:
        settings.VIDEO_BITRATE = body.video_bitrate
    if body.audio_bitrate is not None:
        settings.AUDIO_BITRATE = body.audio_bitrate
    return {"message": "Settings updated"}


# ── WebSocket ─────────────────────────────────────────────────────────────────

@router.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await manager.connect(ws)

    # Immediately send current state to newly connected client
    await manager.send_to(ws, {
        "type": "init",
        "data": stream_engine.get_status(),
    })

    try:
        while True:
            # Keep connection alive — client can send pings
            raw = await ws.receive_text()
            try:
                msg = json.loads(raw)
                if msg.get("type") == "ping":
                    await manager.send_to(ws, {"type": "pong", "data": {}})
            except json.JSONDecodeError:
                pass
    except WebSocketDisconnect:
        manager.disconnect(ws)
