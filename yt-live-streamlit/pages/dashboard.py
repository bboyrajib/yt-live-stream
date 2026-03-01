"""
pages/dashboard.py — Main overview page.

Shows: stream state, uptime, now playing, stream controls, quick stats.
Auto-refreshes every 5 seconds when stream is live.
"""
import time
import streamlit as st
import api
import components as C


def render():
    C.section_header("Dashboard", "Stream overview & controls")

    # ── Fetch status ──────────────────────────────────────────────────────────
    status = api.get_stream_status()
    if not status:
        st.warning("Could not fetch stream status.")
        if st.button("🔄 Retry"):
            st.rerun()
        return

    state         = status.get("state", "IDLE")
    uptime        = status.get("uptime_seconds", 0)
    current_track = status.get("current_track")
    failures      = status.get("failures", 0)
    pid           = status.get("pid")

    # ── Top row: status + now playing ─────────────────────────────────────────
    col_status, col_now, col_uptime = st.columns([1, 2, 1])

    with col_status:
        st.markdown("**Stream Status**")
        C.status_badge(state)

    with col_now:
        C.now_playing_card(
            title=current_track.get("title") if current_track else None,
            artist=current_track.get("artist") if current_track else None,
        )

    with col_uptime:
        C.metric_card(
            "Uptime",
            C.format_uptime(uptime),
            f"PID {pid}" if pid else "No process",
            color="#22c55e" if state == "LIVE" else "#475569",
        )

    C.divider()

    # ── Stream Controls ───────────────────────────────────────────────────────
    st.markdown("**Stream Controls**")
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        disabled = state in ("LIVE", "STARTING", "RESTARTING")
        if st.button("▶ Start", use_container_width=True, type="primary", disabled=disabled):
            with st.spinner("Starting stream..."):
                result = api.stream_start()
                if result:
                    st.success("Stream starting!")
                    time.sleep(1)
                    st.rerun()

    with col2:
        disabled = state == "IDLE"
        if st.button("■ Stop", use_container_width=True, disabled=disabled):
            with st.spinner("Stopping stream..."):
                result = api.stream_stop()
                if result:
                    st.success("Stream stopped.")
                    time.sleep(1)
                    st.rerun()

    with col3:
        if st.button("↺ Restart", use_container_width=True):
            with st.spinner("Restarting stream..."):
                result = api.stream_restart()
                if result:
                    st.success("Stream restarting!")
                    time.sleep(2)
                    st.rerun()

    with col4:
        if st.button("🔄 Refresh", use_container_width=True):
            st.rerun()

    C.divider()

    # ── Stats row ─────────────────────────────────────────────────────────────
    playlist_data = api.get_playlist()
    total_tracks  = playlist_data.get("total_tracks", "—") if playlist_data else "—"
    current_mood  = playlist_data.get("current_mood") if playlist_data else None

    col_a, col_b, col_c = st.columns(3)
    with col_a:
        C.metric_card(
            "Crash Failures",
            str(failures),
            "Resets on successful stream",
            color="#ef4444" if failures > 0 else "#22c55e",
        )
    with col_b:
        C.metric_card("Active Tracks", str(total_tracks), "In rotation", color="#6366f1")
    with col_c:
        C.metric_card("Active Mood", current_mood or "general", "Playlist filter", color="#f59e0b")

    # ── Error banner ──────────────────────────────────────────────────────────
    if state == "ERROR":
        st.markdown("<br>", unsafe_allow_html=True)
        st.error(
            "⚠️ Stream is in ERROR state — max crash retries reached. "
            "Check the **Logs** page for details, then use **Restart** to recover.",
            icon="🚨",
        )

    # ── Auto-refresh when live ────────────────────────────────────────────────
    if state in ("LIVE", "RESTARTING", "STARTING"):
        st.markdown(
            '<div style="color:#475569; font-size:.75rem; margin-top:1rem;">'
            '⟳ Auto-refreshing every 5s</div>',
            unsafe_allow_html=True,
        )
        time.sleep(5)
        st.rerun()
