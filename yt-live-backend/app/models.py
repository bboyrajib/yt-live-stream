from datetime import datetime, UTC
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text
from app.database import Base


class Track(Base):
    __tablename__ = "tracks"

    id         = Column(Integer, primary_key=True, index=True)
    title      = Column(String(255), nullable=False)
    artist     = Column(String(255), nullable=True)
    mood       = Column(String(64), default="general")   # general / chill / energetic / etc.
    duration   = Column(Float, nullable=True)             # seconds
    file_path  = Column(String(512), nullable=False, unique=True)
    file_size  = Column(Integer, nullable=True)           # bytes
    active     = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC))


class StreamEvent(Base):
    __tablename__ = "stream_events"

    id         = Column(Integer, primary_key=True)
    event_type = Column(String(32), nullable=False)   # START / STOP / CRASH / RESTART / TRACK_CHANGE
    track_id   = Column(Integer, nullable=True)
    message    = Column(Text, nullable=True)
    timestamp  = Column(DateTime, default=lambda: datetime.now(UTC))


class AppSetting(Base):
    __tablename__ = "app_settings"

    key   = Column(String(128), primary_key=True)
    value = Column(Text, nullable=True)
