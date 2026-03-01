import random
import logging
from collections import deque
from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Track

logger = logging.getLogger(__name__)

# Never repeat within last N tracks — but capped at (library_size - 1)
# so a small library always has at least one eligible track.
MAX_RECENT = 15


class PlaylistEngine:
    def __init__(self):
        self.recent_ids: deque[int] = deque(maxlen=MAX_RECENT)
        self.override_queue: list[Track] = []
        self.active_mood: Optional[str] = None
        self._upcoming_preview: list[Track] = []

    async def next_track(self, session: AsyncSession) -> Optional[Track]:
        # 1. Manual override takes priority
        if self.override_queue:
            track = self.override_queue.pop(0)
            self.recent_ids.append(track.id)
            logger.info(f"Override: playing '{track.title}'")
            return track

        # 2. Fetch all active tracks (optionally filtered by mood)
        query = select(Track).where(Track.active == True)  # noqa: E712
        if self.active_mood:
            query = query.where(Track.mood == self.active_mood)

        result = await session.execute(query)
        all_tracks = result.scalars().all()

        if not all_tracks:
            logger.warning("No active tracks in database.")
            return None

        # 3. Scale no-repeat window to library size.
        #    With 1 track:  window=0 → always eligible (infinite loop).
        #    With 5 tracks: window=4 → no immediate repeat.
        #    With 20+ tracks: window=15 (MAX_RECENT).
        effective_limit = min(MAX_RECENT, len(all_tracks) - 1)

        # 4. Build eligible list — exclude recently played up to effective_limit
        recent_slice = set(list(self.recent_ids)[-effective_limit:]) if effective_limit > 0 else set()
        eligible = [t for t in all_tracks if t.id not in recent_slice]

        # 5. Safety fallback — should never happen with the scaling above,
        #    but if somehow eligible is empty just use the full list.
        if not eligible:
            logger.info("Eligible list empty after filtering — resetting recent history.")
            self.recent_ids.clear()
            eligible = list(all_tracks)

        # 6. Random selection
        track = random.choice(eligible)
        self.recent_ids.append(track.id)

        # 7. Pre-compute upcoming preview for dashboard (next ~20)
        remaining = [t for t in eligible if t.id != track.id]
        random.shuffle(remaining)
        self._upcoming_preview = remaining[:20]

        logger.info(f"Next track: '{track.title}' (mood={track.mood}, "
                    f"library={len(all_tracks)}, eligible={len(eligible)})")
        return track

    def force_next(self, track: Track):
        """Insert a specific track as the very next to play."""
        self.override_queue = [t for t in self.override_queue if t.id != track.id]
        self.override_queue.insert(0, track)
        logger.info(f"Force-queued: '{track.title}'")

    def set_mood(self, mood: Optional[str]):
        self.active_mood = mood
        logger.info(f"Active mood set to: {mood}")

    def get_upcoming(self) -> list[Track]:
        return list(self._upcoming_preview)

    def get_override_queue(self) -> list[Track]:
        return list(self.override_queue)
