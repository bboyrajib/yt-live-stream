from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.core.logger import setup_logging
from app.database import init_db
from app.services.stream_engine import stream_engine
from app.routers import auth, stream, playlist, logs, health


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── Startup ───────────────────────────────────────────────────────────────
    setup_logging()
    await init_db()

    import logging
    logging.getLogger(__name__).info("✅  YT Live backend started.")

    yield

    # ── Shutdown ──────────────────────────────────────────────────────────────
    import logging
    logging.getLogger(__name__).info("🛑  Shutting down — stopping stream engine.")
    await stream_engine.stop()


app = FastAPI(
    title="YT Live API",
    description="24/7 YouTube Live Music Streaming — Admin API",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(auth.router,     prefix="/auth")
app.include_router(stream.router,   prefix="/stream")
app.include_router(playlist.router, prefix="/playlist")
app.include_router(logs.router,     prefix="/logs")
app.include_router(health.router)
