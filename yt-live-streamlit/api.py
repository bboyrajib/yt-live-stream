"""
api.py — Thin wrapper around the FastAPI backend.
All HTTP calls live here. Pages import from this module only.
"""
import requests
import streamlit as st
from typing import Optional

# ── Helpers ───────────────────────────────────────────────────────────────────

def _base() -> str:
    return st.session_state.get("api_url", "http://localhost:8000")


def _headers() -> dict:
    token = st.session_state.get("access_token")
    return {"Authorization": f"Bearer {token}"} if token else {}


def _get(path: str, params: dict = None) -> Optional[dict]:
    try:
        r = requests.get(f"{_base()}{path}", headers=_headers(), params=params, timeout=8)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.ConnectionError:
        st.error("❌ Cannot reach backend. Is it running?")
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 401:
            st.warning("Session expired — please log in again.")
            st.session_state.pop("access_token", None)
            st.rerun()
        else:
            st.error(f"API error: {e.response.status_code} — {e.response.text[:200]}")
    except Exception as e:
        st.error(f"Unexpected error: {e}")
    return None


def _post(path: str, json: dict = None, data: dict = None, files=None) -> Optional[dict]:
    try:
        r = requests.post(
            f"{_base()}{path}",
            headers=_headers() if not files else _headers(),  # requests handles Content-Type for multipart
            json=json,
            data=data,
            files=files,
            timeout=30,
        )
        r.raise_for_status()
        return r.json()
    except requests.exceptions.ConnectionError:
        st.error("❌ Cannot reach backend. Is it running?")
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 401:
            st.warning("Session expired — please log in again.")
            st.session_state.pop("access_token", None)
            st.rerun()
        else:
            st.error(f"API error {e.response.status_code}: {e.response.text[:300]}")
    except Exception as e:
        st.error(f"Unexpected error: {e}")
    return None


def _delete(path: str) -> Optional[dict]:
    try:
        r = requests.delete(f"{_base()}{path}", headers=_headers(), timeout=8)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.HTTPError as e:
        st.error(f"API error {e.response.status_code}: {e.response.text[:200]}")
    except Exception as e:
        st.error(f"Unexpected error: {e}")
    return None


def _patch(path: str, json: dict) -> Optional[dict]:
    try:
        r = requests.patch(f"{_base()}{path}", headers=_headers(), json=json, timeout=8)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.HTTPError as e:
        st.error(f"API error {e.response.status_code}: {e.response.text[:200]}")
    except Exception as e:
        st.error(f"Unexpected error: {e}")
    return None


# ── Auth ──────────────────────────────────────────────────────────────────────

def login(username: str, password: str) -> bool:
    try:
        r = requests.post(
            f"{_base()}/auth/login",
            json={"username": username, "password": password},
            timeout=8,
        )
        if r.status_code == 200:
            data = r.json()
            st.session_state["access_token"]  = data["access_token"]
            st.session_state["refresh_token"] = data["refresh_token"]
            return True
        st.error("Invalid username or password.")
        return False
    except requests.exceptions.ConnectionError:
        st.error("❌ Cannot reach backend. Is it running?")
        return False


def is_logged_in() -> bool:
    return bool(st.session_state.get("access_token"))


def logout():
    st.session_state.pop("access_token", None)
    st.session_state.pop("refresh_token", None)


# ── Health ─────────────────────────────────────────────────────────────────────

def get_health() -> Optional[dict]:
    try:
        r = requests.get(f"{_base()}/health", timeout=4)
        return r.json() if r.status_code == 200 else None
    except Exception:
        return None


# ── Stream ────────────────────────────────────────────────────────────────────

def get_stream_status() -> Optional[dict]:
    return _get("/stream/status")

def stream_start():
    return _post("/stream/start")

def stream_stop():
    return _post("/stream/stop")

def stream_restart():
    return _post("/stream/restart")

def update_stream_settings(payload: dict) -> Optional[dict]:
    return _patch("/stream/settings", payload)


# ── Playlist ──────────────────────────────────────────────────────────────────

def get_playlist() -> Optional[dict]:
    return _get("/playlist")

def get_all_tracks() -> Optional[list]:
    return _get("/playlist/all")

def force_next(track_id: int) -> Optional[dict]:
    return _post("/playlist/force-next", json={"track_id": track_id})

def remove_track(track_id: int) -> Optional[dict]:
    return _delete(f"/playlist/{track_id}")

def set_mood(mood: Optional[str]) -> Optional[dict]:
    return _post(f"/playlist/mood", json=None, data={"mood": mood} if mood else None)

def upload_track(file_bytes: bytes, filename: str, title: str, artist: str, mood: str) -> Optional[dict]:
    return _post(
        "/playlist/upload",
        data={"title": title, "artist": artist, "mood": mood},
        files={"file": (filename, file_bytes)},
    )


# ── Logs ──────────────────────────────────────────────────────────────────────

def get_logs(n: int = 200, source: str = "app") -> Optional[dict]:
    return _get("/logs", params={"n": n, "source": source})
