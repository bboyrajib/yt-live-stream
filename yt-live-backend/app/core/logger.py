import logging
import logging.handlers
import sys
from pathlib import Path
from app.config import settings

LOG_DIR = Path("/app/logs")
LOG_DIR.mkdir(parents=True, exist_ok=True)


def setup_logging():
    level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)

    fmt = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Console handler
    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(fmt)
    console.setLevel(level)

    # Rotating file handler — keeps 7 days of logs
    file_handler = logging.handlers.TimedRotatingFileHandler(
        LOG_DIR / "app.log",
        when="midnight",
        backupCount=7,
        encoding="utf-8",
    )
    file_handler.setFormatter(fmt)
    file_handler.setLevel(level)

    # FFmpeg stderr gets its own file
    ffmpeg_handler = logging.handlers.TimedRotatingFileHandler(
        LOG_DIR / "ffmpeg.log",
        when="midnight",
        backupCount=3,
        encoding="utf-8",
    )
    ffmpeg_handler.setFormatter(fmt)

    root = logging.getLogger()
    root.setLevel(level)
    root.addHandler(console)
    root.addHandler(file_handler)

    logging.getLogger("ffmpeg").addHandler(ffmpeg_handler)
    logging.getLogger("ffmpeg").propagate = True

    # Silence noisy libraries
    logging.getLogger("watchfiles").setLevel(logging.WARNING)
