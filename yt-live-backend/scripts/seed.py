#!/usr/bin/env python3
"""
Seed script — adds dummy track records pointing to real files in /data/music.
Run inside the container: docker compose exec backend python scripts/seed.py
Or locally: python scripts/seed.py (needs .env loaded)
"""
import asyncio
import sys
import os
from pathlib import Path

# Allow running from project root
sys.path.insert(0, str(Path(__file__).parent.parent))

os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./data/app.db")
os.environ.setdefault("MUSIC_DIR", "./data/music")


async def seed():
    from app.database import init_db, AsyncSessionLocal
    from app.models import Track

    await init_db()

    music_dir = Path(os.environ["MUSIC_DIR"])
    if not music_dir.exists():
        print(f"Music dir '{music_dir}' not found. Creating it.")
        music_dir.mkdir(parents=True)

    extensions = {".mp3", ".flac", ".wav", ".ogg", ".m4a", ".aac"}
    files = [f for f in music_dir.iterdir() if f.suffix.lower() in extensions]

    if not files:
        print("⚠️  No audio files found in music directory.")
        print(f"    Drop some .mp3 files into: {music_dir.resolve()}")
        return

    async with AsyncSessionLocal() as session:
        from sqlalchemy import select
        for f in files:
            existing = await session.execute(
                select(Track).where(Track.file_path == str(f))
            )
            if existing.scalar_one_or_none():
                print(f"  Skip (already in DB): {f.name}")
                continue

            # Try to read metadata
            title = f.stem
            artist = None
            duration = None
            try:
                from mutagen import File as MutagenFile
                audio = MutagenFile(f)
                if audio:
                    tags = audio.tags or {}
                    title = str(tags.get("TIT2", tags.get("title", [f.stem]))[0])
                    artist_tag = tags.get("TPE1", tags.get("artist", [None]))[0]
                    artist = str(artist_tag) if artist_tag else None
                    if audio.info:
                        duration = round(audio.info.length, 2)
            except Exception:
                pass

            track = Track(
                title=title,
                artist=artist,
                mood="general",
                file_path=str(f),
                file_size=f.stat().st_size,
                duration=duration,
            )
            session.add(track)
            print(f"  ✅ Added: {title}" + (f" — {artist}" if artist else ""))

        await session.commit()
    print("\nSeed complete.")


if __name__ == "__main__":
    asyncio.run(seed())
