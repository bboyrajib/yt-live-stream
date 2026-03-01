from pathlib import Path
from fastapi import APIRouter, Depends, Query
from app.deps import require_auth
from app.schemas import LogsResponse

router = APIRouter(tags=["logs"])

LOG_FILE = Path("/app/logs/app.log")
FFMPEG_LOG = Path("/app/logs/ffmpeg.log")


@router.get("", response_model=LogsResponse)
async def get_logs(
    n: int = Query(default=200, ge=1, le=2000),
    source: str = Query(default="app", pattern="^(app|ffmpeg)$"),
    _: dict = Depends(require_auth),
):
    path = LOG_FILE if source == "app" else FFMPEG_LOG

    if not path.exists():
        return LogsResponse(lines=[], count=0)

    # Read last N lines efficiently
    lines = _tail(path, n)
    return LogsResponse(lines=lines, count=len(lines))


def _tail(path: Path, n: int) -> list[str]:
    """Memory-efficient tail of a text file."""
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            # For small files just read all; for large files seek from end
            f.seek(0, 2)
            size = f.tell()
            if size < 65536:
                f.seek(0)
                return f.read().splitlines()[-n:]
            # Estimate ~120 bytes per line, read enough from end
            chunk = min(size, n * 150)
            f.seek(size - chunk)
            return f.read().splitlines()[-n:]
    except Exception:
        return []
