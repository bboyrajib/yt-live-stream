"""
pages/playlist.py — Full playlist management.

- View all tracks with metadata
- Upload new audio files
- Force a specific track as next
- Deactivate (remove) tracks
- Set mood filter
"""
import streamlit as st
import pandas as pd
import api
import components as C


def render():
    C.section_header("Playlist Manager", "Manage your music library and rotation")

    # ── Top controls row ──────────────────────────────────────────────────────
    col_mood, col_refresh, col_spacer = st.columns([2, 1, 3])

    with col_mood:
        mood_options = [None] + C.MOOD_OPTIONS
        mood_labels  = ["All moods"] + C.MOOD_OPTIONS
        selected_mood_label = st.selectbox(
            "Filter by mood",
            options=mood_labels,
            index=0,
            label_visibility="collapsed",
        )
        selected_mood = None if selected_mood_label == "All moods" else selected_mood_label

        if st.button("Apply mood filter", use_container_width=True):
            result = api.set_mood(selected_mood)
            if result:
                st.success(f"Mood set to: {selected_mood or 'all'}")

    with col_refresh:
        if st.button("🔄 Refresh", use_container_width=True):
            st.rerun()

    C.divider()

    # ── Upload section ────────────────────────────────────────────────────────
    with st.expander("⬆️  Upload New Track", expanded=False):
        with st.form("upload_form", clear_on_submit=True):
            uploaded = st.file_uploader(
                "Audio file",
                type=["mp3", "flac", "wav", "ogg", "m4a", "aac"],
                help="Max 200 MB",
            )
            col_t, col_a = st.columns(2)
            with col_t:
                title  = st.text_input("Title *", placeholder="Track title")
            with col_a:
                artist = st.text_input("Artist", placeholder="Artist name (optional)")

            mood = st.selectbox("Mood tag", options=C.MOOD_OPTIONS, index=0)
            submitted = st.form_submit_button("Upload Track", type="primary", use_container_width=True)

        if submitted:
            if not uploaded:
                st.warning("Please select a file to upload.")
            elif not title.strip():
                st.warning("Title is required.")
            else:
                with st.spinner(f"Uploading {uploaded.name}..."):
                    result = api.upload_track(
                        file_bytes=uploaded.read(),
                        filename=uploaded.name,
                        title=title.strip(),
                        artist=artist.strip() or None,
                        mood=mood,
                    )
                if result:
                    st.success(f"✅ Uploaded: **{result['title']}**")
                    st.rerun()

    C.divider()

    # ── Track list ────────────────────────────────────────────────────────────
    tracks = api.get_all_tracks()
    if tracks is None:
        st.warning("Could not fetch tracks.")
        return

    if not tracks:
        st.info("No tracks in library yet. Upload some music above!")
        return

    # ── Summary ───────────────────────────────────────────────────────────────
    active   = [t for t in tracks if t.get("active")]
    inactive = [t for t in tracks if not t.get("active")]

    col_a, col_b = st.columns(2)
    with col_a:
        C.metric_card("Active Tracks", str(len(active)), "In rotation", color="#22c55e")
    with col_b:
        C.metric_card("Inactive Tracks", str(len(inactive)), "Soft-deleted", color="#475569")

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Filter ────────────────────────────────────────────────────────────────
    show_inactive = st.checkbox("Show inactive tracks", value=False)
    display = tracks if show_inactive else active

    # ── Search ────────────────────────────────────────────────────────────────
    search = st.text_input("🔍 Search tracks", placeholder="Title or artist...", label_visibility="collapsed")
    if search:
        q = search.lower()
        display = [
            t for t in display
            if q in (t.get("title") or "").lower()
            or q in (t.get("artist") or "").lower()
        ]

    if not display:
        st.info("No tracks match your search.")
        return

    # ── Table ─────────────────────────────────────────────────────────────────
    st.markdown(f"**{len(display)} tracks**")

    # Build display dataframe
    rows = []
    for t in display:
        rows.append({
            "ID":       t["id"],
            "Title":    t["title"],
            "Artist":   t.get("artist") or "—",
            "Mood":     t.get("mood") or "general",
            "Duration": C.format_duration(t.get("duration")),
            "Size":     C.format_size(t.get("file_size")),
            "Active":   "✅" if t.get("active") else "❌",
        })

    df = pd.DataFrame(rows)
    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "ID":       st.column_config.NumberColumn("ID", width="small"),
            "Title":    st.column_config.TextColumn("Title", width="large"),
            "Artist":   st.column_config.TextColumn("Artist"),
            "Mood":     st.column_config.TextColumn("Mood", width="small"),
            "Duration": st.column_config.TextColumn("Duration", width="small"),
            "Size":     st.column_config.TextColumn("Size", width="small"),
            "Active":   st.column_config.TextColumn("Active", width="small"),
        },
    )

    C.divider()

    # ── Per-track actions ─────────────────────────────────────────────────────
    st.markdown("**Track Actions**")

    col_fn, col_rm = st.columns(2)

    with col_fn:
        st.markdown("**▶ Force Next**")
        fn_options = {f"{t['id']} — {t['title']}": t["id"] for t in active}
        fn_selected = st.selectbox(
            "Select track to force-play next",
            options=list(fn_options.keys()),
            label_visibility="collapsed",
        )
        if st.button("Set as Next Track", type="primary"):
            tid = fn_options[fn_selected]
            result = api.force_next(tid)
            if result:
                st.success(result.get("message", "Done!"))

    with col_rm:
        st.markdown("**🗑 Deactivate Track**")
        rm_options = {f"{t['id']} — {t['title']}": t["id"] for t in active}
        rm_selected = st.selectbox(
            "Select track to deactivate",
            options=list(rm_options.keys()),
            label_visibility="collapsed",
            key="rm_select",
        )
        if st.button("Deactivate Track", type="secondary"):
            tid = rm_options[rm_selected]
            result = api.remove_track(tid)
            if result:
                st.warning(result.get("message", "Deactivated."))
                st.rerun()
