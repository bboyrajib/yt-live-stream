from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


# ── Auth ──────────────────────────────────────────────────────────────────────

class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


# ── Track ─────────────────────────────────────────────────────────────────────

class TrackBase(BaseModel):
    title: str
    artist: Optional[str] = None
    mood: str = "general"


class TrackCreate(TrackBase):
    file_path: str
    duration: Optional[float] = None
    file_size: Optional[int] = None


class TrackOut(TrackBase):
    id: int
    duration: Optional[float]
    file_path: str
    file_size: Optional[int]
    active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class TrackUpdate(BaseModel):
    title: Optional[str] = None
    artist: Optional[str] = None
    mood: Optional[str] = None
    active: Optional[bool] = None


# ── Playlist ──────────────────────────────────────────────────────────────────

class PlaylistResponse(BaseModel):
    upcoming: List[TrackOut]
    total_tracks: int
    current_mood: Optional[str]


class ForceNextRequest(BaseModel):
    track_id: int


# ── Stream ────────────────────────────────────────────────────────────────────

class CurrentTrack(BaseModel):
    id: int
    title: str
    artist: Optional[str] = None
    mood: Optional[str] = None
    duration: Optional[float] = None


class StreamStatus(BaseModel):
    state: str
    uptime_seconds: float
    current_track: Optional[CurrentTrack] = None
    failures: int
    pid: Optional[int] = None


class StreamSettings(BaseModel):
    stream_key: Optional[str] = None
    video_bitrate: Optional[int] = Field(None, ge=500, le=8000)
    audio_bitrate: Optional[int] = Field(None, ge=64, le=320)
    overlay_enabled: Optional[bool] = None


# ── Logs ──────────────────────────────────────────────────────────────────────

class LogLine(BaseModel):
    timestamp: str
    level: str
    message: str


class LogsResponse(BaseModel):
    lines: List[str]
    count: int


# ── WebSocket messages ────────────────────────────────────────────────────────

class WSMessage(BaseModel):
    type: str   # init / now_playing / stream_status / log / stream_error
    data: dict
