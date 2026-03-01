import time
from fastapi import APIRouter
from app.services.stream_engine import stream_engine

router = APIRouter(tags=["health"])

_start_time = time.time()


@router.get("/health")
async def health():
    return {
        "status": "ok",
        "stream_state": stream_engine.state,
        "app_uptime_seconds": round(time.time() - _start_time, 1),
    }
