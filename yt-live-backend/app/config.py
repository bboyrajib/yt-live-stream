from pydantic_settings import BaseSettings
from pydantic import field_validator
from typing import List


class Settings(BaseSettings):
    # Auth
    JWT_SECRET: str = "dev_secret_change_in_production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Admin credentials
    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD: str = "admin"

    # YouTube
    STREAM_KEY: str = "xxxx-xxxx-xxxx-xxxx-xxxx"

    # Stream encoding
    VIDEO_BITRATE: int = 2500
    AUDIO_BITRATE: int = 128
    VIDEO_WIDTH: int = 1280
    VIDEO_HEIGHT: int = 720

    # Paths
    DATABASE_URL: str = "sqlite+aiosqlite:////data/app.db"
    MUSIC_DIR: str = "/data/music"
    OVERLAY_PATH: str = "/data/overlay/now_playing.txt"

    # App
    CORS_ORIGINS: str = "http://localhost:3000"
    LOG_LEVEL: str = "INFO"

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",")]

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
