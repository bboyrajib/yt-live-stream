import shutil
import logging
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.deps import require_auth
from app.models import Track
from app.schemas import TrackOut, PlaylistResponse, ForceNextRequest, TrackUpdate
from app.services.stream_engine import stream_engine
from app.config import settings

router = APIRouter(tags=["playlist"])
logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {".mp3", ".flac", ".wav", ".ogg", ".m4a", ".aac"}
MAX_UPLOAD_MB = 200


@router.get("", response_model=PlaylistResponse)
async def get_playlist(
    _: dict = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
):
    total = (await db.execute(select(func.count()).where(Track.active == True))).scalar()  # noqa: E712
    upcoming = stream_engine.playlist.get_upcoming()

    # Fallback: if engine hasn't run yet, pull 20 random from DB
    if not upcoming:
        result = await db.execute(
            select(Track).where(Track.active == True).limit(20)  # noqa: E712
        )
        upcoming = result.scalars().all()

    return PlaylistResponse(
        upcoming=upcoming,
        total_tracks=total or 0,
        current_mood=stream_engine.playlist.active_mood,
    )


@router.get("/all", response_model=list[TrackOut])
async def list_all_tracks(
    _: dict = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Track).order_by(Track.created_at.desc()))
    return result.scalars().all()


@router.post("/upload", response_model=TrackOut)
async def upload_track(
    file: UploadFile = File(...),
    title: str = Form(...),
    artist: str = Form(None),
    mood: str = Form("general"),
    _: dict = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
):
    # Validate extension
    suffix = Path(file.filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{suffix}'. Allowed: {ALLOWED_EXTENSIONS}",
        )

    # Validate size
    content = await file.read()
    size_mb = len(content) / (1024 * 1024)
    if size_mb > MAX_UPLOAD_MB:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File too large ({size_mb:.1f} MB). Max {MAX_UPLOAD_MB} MB.",
        )

    # Save to disk
    music_dir = Path(settings.MUSIC_DIR)
    music_dir.mkdir(parents=True, exist_ok=True)
    dest = music_dir / file.filename

    # Avoid overwriting — append counter if needed
    counter = 1
    while dest.exists():
        dest = music_dir / f"{Path(file.filename).stem}_{counter}{suffix}"
        counter += 1

    dest.write_bytes(content)
    logger.info(f"Uploaded track: {dest}")

    # Extract duration via mutagen
    duration = _get_duration(dest)

    track = Track(
        title=title,
        artist=artist,
        mood=mood,
        file_path=str(dest),
        file_size=len(content),
        duration=duration,
    )
    db.add(track)
    await db.commit()
    await db.refresh(track)
    return track


@router.patch("/{track_id}", response_model=TrackOut)
async def update_track(
    track_id: int,
    body: TrackUpdate,
    _: dict = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
):
    track = await db.get(Track, track_id)
    if not track:
        raise HTTPException(status_code=404, detail="Track not found")
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(track, field, value)
    await db.commit()
    await db.refresh(track)
    return track


@router.delete("/{track_id}")
async def remove_track(
    track_id: int,
    _: dict = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
):
    track = await db.get(Track, track_id)
    if not track:
        raise HTTPException(status_code=404, detail="Track not found")
    track.active = False   # Soft delete — keeps history intact
    await db.commit()
    return {"message": f"Track '{track.title}' deactivated."}


@router.post("/force-next")
async def force_next(
    body: ForceNextRequest,
    _: dict = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
):
    track = await db.get(Track, body.track_id)
    if not track or not track.active:
        raise HTTPException(status_code=404, detail="Track not found or inactive")
    stream_engine.playlist.force_next(track)
    return {"message": f"'{track.title}' queued as next track."}


@router.post("/mood")
async def set_mood(
    mood: str | None = None,
    _: dict = Depends(require_auth),
):
    stream_engine.playlist.set_mood(mood)
    return {"message": f"Mood set to: {mood}"}


# ── Helpers ───────────────────────────────────────────────────────────────────

def _get_duration(path: Path) -> float | None:
    try:
        from mutagen import File as MutagenFile
        audio = MutagenFile(path)
        if audio and audio.info:
            return round(audio.info.length, 2)
    except Exception as e:
        logger.warning(f"Could not read duration for {path}: {e}")
    return None
