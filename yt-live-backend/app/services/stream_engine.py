import asyncio
import logging
import time
from enum import Enum
from pathlib import Path
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import AsyncSessionLocal
from app.models import Track, StreamEvent
from app.services.broadcast import manager
from app.services.overlay import write_overlay, clear_overlay
from app.services.playlist_engine import PlaylistEngine

logger = logging.getLogger(__name__)
ffmpeg_logger = logging.getLogger("ffmpeg")

MAX_FAILURES = 3
BASE_BACKOFF = 5  # seconds


class StreamState(str, Enum):
    IDLE       = "IDLE"
    STARTING   = "STARTING"
    LIVE       = "LIVE"
    ERROR      = "ERROR"
    STOPPING   = "STOPPING"
    RESTARTING = "RESTARTING"


class StreamEngine:
    def __init__(self):
        self.state: StreamState    = StreamState.IDLE
        self.process: Optional[asyncio.subprocess.Process] = None
        self.current_track: Optional[Track] = None
        self.start_time: Optional[float]   = None
        self.failures: int                 = 0
        self.playlist: PlaylistEngine      = PlaylistEngine()
        self._task: Optional[asyncio.Task] = None
        self._stderr_task: Optional[asyncio.Task] = None

    # ── Public control methods ────────────────────────────────────────────────

    async def start(self):
        if self.state in (StreamState.LIVE, StreamState.STARTING):
            logger.warning("Stream already running, ignoring start.")
            return
        logger.info("Stream start requested.")
        self.failures = 0
        self._task = asyncio.create_task(self._supervisor_loop())

    async def stop(self):
        logger.info("Stream stop requested.")
        self.state = StreamState.STOPPING
        await self._kill_ffmpeg()
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        self.state = StreamState.IDLE
        self.current_track = None
        self.start_time = None
        clear_overlay()
        await self._broadcast_status()
        await self._log_event("STOP", message="Stream stopped by admin.")

    async def restart(self):
        logger.info("Stream restart requested.")
        await self.stop()
        await asyncio.sleep(2)
        await self.start()

    # ── Supervisor loop ───────────────────────────────────────────────────────

    async def _supervisor_loop(self):
        """
        Main loop: select track → spawn FFmpeg → wait for exit → repeat.
        Handles crashes with exponential backoff up to MAX_FAILURES.
        """
        while self.state != StreamState.STOPPING:
            async with AsyncSessionLocal() as session:
                track = await self.playlist.next_track(session)

            if not track:
                logger.error("No tracks available — stream cannot start.")
                self.state = StreamState.ERROR
                await self._broadcast_status()
                return

            self.current_track = track
            self.state = StreamState.STARTING

            write_overlay(track.title, track.artist)
            await self._broadcast_now_playing(track)

            cmd = self._build_ffmpeg_cmd(track.file_path)
            logger.info(f"Launching FFmpeg for: '{track.title}'")
            logger.debug(f"FFmpeg cmd: {' '.join(cmd)}")

            try:
                self.process = await asyncio.create_subprocess_exec(
                    *cmd,
                    stdout=asyncio.subprocess.DEVNULL,
                    stderr=asyncio.subprocess.PIPE,
                )
            except FileNotFoundError:
                logger.critical("FFmpeg not found. Is it installed?")
                self.state = StreamState.ERROR
                await self._broadcast_status()
                return

            self.state = StreamState.LIVE
            self.start_time = time.time()
            await self._broadcast_status()
            await self._log_event("START", track_id=track.id, message=f"Started: {track.title}")

            # Pipe FFmpeg stderr to logger + WebSocket in background
            self._stderr_task = asyncio.create_task(self._pipe_stderr())

            ret = await self.process.wait()

            if self._stderr_task:
                self._stderr_task.cancel()

            # ── Intentional stop ──────────────────────────────────────────────
            if self.state == StreamState.STOPPING:
                break

            # ── Normal track end (ret == 0) ───────────────────────────────────
            if ret == 0:
                logger.info(f"Track finished normally: '{track.title}'")
                self.failures = 0
                # Loop continues — next track selected at top
                continue

            # ── Crash (ret != 0) ──────────────────────────────────────────────
            self.failures += 1
            logger.error(f"FFmpeg exited with code {ret}. Failure {self.failures}/{MAX_FAILURES}")
            await self._log_event("CRASH", track_id=track.id, message=f"FFmpeg exit code {ret}")

            if self.failures >= MAX_FAILURES:
                logger.critical("Max failures reached. Stream entering ERROR state.")
                self.state = StreamState.ERROR
                await self._broadcast_status()
                await manager.broadcast({"type": "stream_error", "data": {
                    "message": f"Stream crashed {MAX_FAILURES} times. Manual restart required."
                }})
                return

            # Exponential backoff before retry
            backoff = BASE_BACKOFF * (2 ** (self.failures - 1))
            logger.info(f"Retrying in {backoff}s...")
            self.state = StreamState.RESTARTING
            await self._broadcast_status()
            await asyncio.sleep(backoff)

        self.state = StreamState.IDLE
        self.current_track = None
        await self._broadcast_status()

    # ── FFmpeg command builder ────────────────────────────────────────────────

    def _build_ffmpeg_cmd(self, file_path: str) -> list[str]:
        overlay_path = settings.OVERLAY_PATH

        # Check if the overlay file exists; fall back to blank text if not
        if not Path(overlay_path).exists():
            Path(overlay_path).parent.mkdir(parents=True, exist_ok=True)
            Path(overlay_path).write_text("")

        return [
            "ffmpeg",
            "-re",                          # Read input at native frame rate
            "-i", file_path,                # Audio input

            # ── Video: black background with drawtext overlay ──────────────
            "-f", "lavfi",
            "-i", f"color=black:size={settings.VIDEO_WIDTH}x{settings.VIDEO_HEIGHT}:rate=30",

            # Map video from lavfi, audio from file
            "-map", "1:v",
            "-map", "0:a",

            # Drawtext: reads textfile on each frame render, so it updates live
            "-vf", (
                f"drawtext="
                f"fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:"
                f"textfile={overlay_path}:"
                f"reload=1:"
                f"fontsize=36:"
                f"fontcolor=white:"
                f"x=60:"
                f"y=h-th-60:"
                f"box=1:boxcolor=black@0.5:boxborderw=12"
            ),

            # ── Video encoding ─────────────────────────────────────────────
            "-c:v", "libx264",
            "-preset", "veryfast",
            "-tune", "stillimage",          # Optimized for static video
            "-b:v", f"{settings.VIDEO_BITRATE}k",
            "-maxrate", f"{settings.VIDEO_BITRATE}k",
            "-bufsize", f"{settings.VIDEO_BITRATE * 2}k",
            "-g", "60",                     # Keyframe every 2s at 30fps

            # ── Audio encoding ─────────────────────────────────────────────
            "-c:a", "aac",
            "-b:a", f"{settings.AUDIO_BITRATE}k",
            "-ar", "44100",
            "-ac", "2",

            # ── Output ─────────────────────────────────────────────────────
            "-f", "flv",
            f"rtmp://a.rtmp.youtube.com/live2/{settings.STREAM_KEY}",
        ]

    # ── Helpers ───────────────────────────────────────────────────────────────

    async def _kill_ffmpeg(self):
        if self.process and self.process.returncode is None:
            try:
                self.process.terminate()
                await asyncio.wait_for(self.process.wait(), timeout=5)
            except asyncio.TimeoutError:
                self.process.kill()
            except Exception as e:
                logger.warning(f"Error killing FFmpeg: {e}")

    async def _pipe_stderr(self):
        """Read FFmpeg stderr line by line and broadcast to WebSocket clients."""
        if not self.process or not self.process.stderr:
            return
        try:
            async for raw in self.process.stderr:
                line = raw.decode("utf-8", errors="replace").strip()
                if not line:
                    continue
                ffmpeg_logger.debug(line)
                await manager.broadcast({"type": "log", "data": {"message": line, "source": "ffmpeg"}})
        except asyncio.CancelledError:
            pass

    async def _broadcast_status(self):
        await manager.broadcast({
            "type": "stream_status",
            "data": {
                "state": self.state.value,
                "uptime_seconds": self._uptime(),
                "current_track": self._track_dict(),
                "failures": self.failures,
                "pid": self.process.pid if self.process and self.process.returncode is None else None,
            }
        })

    async def _broadcast_now_playing(self, track: Track):
        await manager.broadcast({
            "type": "now_playing",
            "data": {
                "id": track.id,
                "title": track.title,
                "artist": track.artist,
                "mood": track.mood,
                "duration": track.duration,
            }
        })

    async def _log_event(self, event_type: str, track_id: int = None, message: str = None):
        try:
            async with AsyncSessionLocal() as session:
                event = StreamEvent(
                    event_type=event_type,
                    track_id=track_id,
                    message=message,
                )
                session.add(event)
                await session.commit()
        except Exception as e:
            logger.error(f"Failed to log stream event: {e}")

    def _uptime(self) -> float:
        if self.start_time and self.state == StreamState.LIVE:
            return round(time.time() - self.start_time, 1)
        return 0.0

    def _track_dict(self) -> dict | None:
        if not self.current_track:
            return None
        t = self.current_track
        return {"id": t.id, "title": t.title, "artist": t.artist,
                "mood": t.mood, "duration": t.duration}

    def get_status(self) -> dict:
        return {
            "state": self.state.value,
            "uptime_seconds": self._uptime(),
            "current_track": self._track_dict(),
            "failures": self.failures,
            "pid": self.process.pid if self.process and self.process.returncode is None else None,
        }


# ── App-wide singleton ────────────────────────────────────────────────────────
stream_engine = StreamEngine()
