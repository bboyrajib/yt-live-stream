"""
pages/settings.py — Runtime settings.

Update stream key, bitrate, backend URL.
"""
import streamlit as st
import api
import components as C


def render():
    C.section_header("Settings", "Runtime stream configuration")

    # ── Fetch current status to show current values ───────────────────────────
    status = api.get_stream_status()

    # ── Stream Key ────────────────────────────────────────────────────────────
    st.markdown("### 🔑 Stream Key")
    st.markdown(
        '<p style="color:#64748b; font-size:.85rem; margin-bottom:1rem;">'
        'Update your YouTube Live stream key. Takes effect on next stream start.</p>',
        unsafe_allow_html=True,
    )

    with st.form("stream_key_form"):
        new_key = st.text_input(
            "New Stream Key",
            type="password",
            placeholder="xxxx-xxxx-xxxx-xxxx-xxxx",
            help="Find this in YouTube Studio → Go Live → Stream key",
        )
        st.caption("⚠️ This updates the key in memory only. Add it to your .env to persist across restarts.")
        if st.form_submit_button("Update Stream Key", type="primary"):
            if not new_key.strip():
                st.warning("Stream key cannot be empty.")
            else:
                result = api.update_stream_settings({"stream_key": new_key.strip()})
                if result:
                    st.success("Stream key updated. Restart the stream to apply.")

    C.divider()

    # ── Encoding ──────────────────────────────────────────────────────────────
    st.markdown("### 🎬 Encoding Settings")
    st.markdown(
        '<p style="color:#64748b; font-size:.85rem; margin-bottom:1rem;">'
        'Lower bitrate = less CPU + bandwidth. Restart stream after changing.</p>',
        unsafe_allow_html=True,
    )

    with st.form("encoding_form"):
        col_v, col_a = st.columns(2)
        with col_v:
            video_bitrate = st.select_slider(
                "Video Bitrate (kbps)",
                options=[500, 1000, 1500, 2000, 2500, 3000, 4000, 5000, 6000, 8000],
                value=2500,
                help="2500 kbps = solid 720p. 4000+ for 1080p.",
            )
        with col_a:
            audio_bitrate = st.select_slider(
                "Audio Bitrate (kbps)",
                options=[64, 96, 128, 160, 192, 256, 320],
                value=128,
                help="128 kbps AAC is CD quality for streaming.",
            )

        if st.form_submit_button("Apply Encoding Settings", type="primary"):
            result = api.update_stream_settings({
                "video_bitrate": video_bitrate,
                "audio_bitrate": audio_bitrate,
            })
            if result:
                st.success(f"Encoding updated: {video_bitrate}k video / {audio_bitrate}k audio")
                st.info("Restart the stream to apply new settings.")

    C.divider()

    # ── Backend connection ────────────────────────────────────────────────────
    st.markdown("### 🔌 Backend Connection")

    with st.form("backend_form"):
        new_url = st.text_input(
            "Backend API URL",
            value=st.session_state.get("api_url", "http://localhost:8000"),
            placeholder="http://localhost:8000",
        )
        if st.form_submit_button("Save Backend URL"):
            st.session_state["api_url"] = new_url.rstrip("/")
            st.success(f"Backend URL updated to: {new_url}")
            st.rerun()

    C.divider()

    # ── Danger zone ───────────────────────────────────────────────────────────
    st.markdown("### ⚠️ Danger Zone")

    col1, col2 = st.columns(2)
    with col1:
        with st.container():
            st.markdown(
                '<div style="background:#2d0a0a; border:1px solid #ef444440; '
                'border-radius:8px; padding:16px; margin-bottom:1rem;">'
                '<div style="color:#ef4444; font-weight:600; margin-bottom:4px;">Force Stop Stream</div>'
                '<div style="color:#94a3b8; font-size:.85rem;">Immediately kills the FFmpeg process.</div>'
                '</div>',
                unsafe_allow_html=True,
            )
            if st.button("■ Force Stop", use_container_width=True):
                result = api.stream_stop()
                if result:
                    st.warning("Stream stopped.")

    with col2:
        with st.container():
            st.markdown(
                '<div style="background:#2d1f00; border:1px solid #f59e0b40; '
                'border-radius:8px; padding:16px; margin-bottom:1rem;">'
                '<div style="color:#f59e0b; font-weight:600; margin-bottom:4px;">Force Restart</div>'
                '<div style="color:#94a3b8; font-size:.85rem;">Stop + start, resets error state.</div>'
                '</div>',
                unsafe_allow_html=True,
            )
            if st.button("↺ Force Restart", use_container_width=True):
                result = api.stream_restart()
                if result:
                    st.success("Stream restarting...")
