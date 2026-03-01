# YT Live Backend

24/7 YouTube Live Music Streaming — FastAPI backend.

## Quick Start (Docker)

```bash
# 1. Copy env file and fill in your values
cp yt-live-backend/.env.example yt-live-backend/.env

# 2. Create data directories and drop in your music
mkdir -p data/music data/overlay logs
cp ~/your-music/*.mp3 data/music/

# 3. Build and start
docker compose up -d --build

# 4. Seed the database with your audio files
docker compose exec backend python scripts/seed.py

# 5. Check health
curl http://localhost:8000/health

# 6. Open interactive API docs
open http://localhost:8000/docs
```

## Environment Variables

| Variable | Description | Default |
|---|---|---|
| `STREAM_KEY` | YouTube Live stream key | required |
| `JWT_SECRET` | Random 64-char secret | required |
| `ADMIN_USERNAME` | Dashboard login username | `admin` |
| `ADMIN_PASSWORD` | Dashboard login password | `admin` |
| `VIDEO_BITRATE` | kbps (500–8000) | `2500` |
| `MUSIC_DIR` | Path to audio files | `/data/music` |

## API Reference

Interactive docs: `http://localhost:8000/docs`

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/auth/login` | No | Get JWT tokens |
| POST | `/auth/refresh` | No | Refresh access token |
| GET | `/health` | No | Liveness check |
| POST | `/stream/start` | ✅ | Start streaming |
| POST | `/stream/stop` | ✅ | Stop streaming |
| POST | `/stream/restart` | ✅ | Restart stream |
| GET | `/stream/status` | ✅ | Current stream state |
| WS | `/stream/ws` | No | Live events (now_playing, logs) |
| GET | `/playlist` | ✅ | Next 20 tracks + total |
| GET | `/playlist/all` | ✅ | All tracks |
| POST | `/playlist/upload` | ✅ | Upload audio file |
| POST | `/playlist/force-next` | ✅ | Force specific track next |
| POST | `/playlist/mood` | ✅ | Filter by mood tag |
| PATCH | `/playlist/{id}` | ✅ | Update track metadata |
| DELETE | `/playlist/{id}` | ✅ | Deactivate track |
| GET | `/logs` | ✅ | Last N log lines |

## WebSocket Events

Connect to `ws://localhost:8000/stream/ws`

```json
// Sent on connect
{ "type": "init", "data": { "state": "IDLE", "uptime_seconds": 0, ... } }

// Track changed
{ "type": "now_playing", "data": { "id": 1, "title": "...", "artist": "..." } }

// Stream state changed
{ "type": "stream_status", "data": { "state": "LIVE", "uptime_seconds": 42 } }

// FFmpeg stderr line
{ "type": "log", "data": { "message": "...", "source": "ffmpeg" } }

// Max retries hit
{ "type": "stream_error", "data": { "message": "Stream crashed 3 times..." } }
```

## OBS Overlay

After starting the stream, an HTML overlay is available at:
- Text file: `/data/overlay/now_playing.txt`
- HTML (for OBS browser source): `http://localhost:8000/static/overlay.html`

## Project Structure

```
app/
├── main.py              # FastAPI app + lifespan
├── config.py            # Settings via pydantic-settings
├── database.py          # SQLite async engine
├── models.py            # SQLAlchemy models
├── schemas.py           # Pydantic schemas
├── deps.py              # JWT auth dependency
├── routers/
│   ├── auth.py          # Login + token refresh
│   ├── stream.py        # Stream control + WebSocket
│   ├── playlist.py      # Track management + upload
│   ├── logs.py          # Log retrieval
│   └── health.py        # Health check
├── services/
│   ├── stream_engine.py # FFmpeg supervisor loop
│   ├── playlist_engine.py # Rotation algorithm
│   ├── broadcast.py     # WebSocket manager
│   └── overlay.py       # now_playing.txt writer
└── core/
    ├── logger.py        # Structured logging
    └── security.py      # JWT + bcrypt helpers
```
