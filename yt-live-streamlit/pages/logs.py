"""
pages/logs.py — Log viewer.

Polls /logs endpoint every few seconds. Filters by level.
Supports both app logs and raw FFmpeg stderr.
"""
import time
import streamlit as st
import api
import components as C


def render():
    C.section_header("Logs", "Application and FFmpeg output")

    # ── Controls ──────────────────────────────────────────────────────────────
    col_src, col_n, col_filter, col_auto, col_refresh = st.columns([1.5, 1, 1.5, 1, 1])

    with col_src:
        source = st.selectbox(
            "Log source",
            options=["app", "ffmpeg"],
            format_func=lambda x: "App logs" if x == "app" else "FFmpeg stderr",
            label_visibility="collapsed",
        )

    with col_n:
        n_lines = st.selectbox(
            "Lines",
            options=[50, 100, 200, 500],
            index=1,
            label_visibility="collapsed",
        )

    with col_filter:
        filter_level = st.selectbox(
            "Filter",
            options=["All", "ERROR", "WARNING", "INFO", "DEBUG"],
            label_visibility="collapsed",
        )

    with col_auto:
        auto_refresh = st.toggle("Auto", value=False, help="Refresh every 3 seconds")

    with col_refresh:
        if st.button("🔄 Refresh", use_container_width=True):
            st.rerun()

    C.divider()

    # ── Fetch logs ────────────────────────────────────────────────────────────
    data = api.get_logs(n=n_lines, source=source)
    if data is None:
        st.warning("Could not fetch logs.")
        return

    lines: list[str] = data.get("lines", [])
    count: int       = data.get("count", 0)

    # ── Filter ────────────────────────────────────────────────────────────────
    if filter_level != "All":
        lines = [l for l in lines if filter_level in l.upper()]

    # ── Stats ─────────────────────────────────────────────────────────────────
    error_count   = sum(1 for l in lines if "ERROR"   in l.upper())
    warning_count = sum(1 for l in lines if "WARNING" in l.upper())

    col_a, col_b, col_c = st.columns(3)
    with col_a:
        C.metric_card("Log Lines", str(count), f"Showing {len(lines)}", color="#6366f1")
    with col_b:
        C.metric_card("Errors", str(error_count), "In current view", color="#ef4444" if error_count else "#22c55e")
    with col_c:
        C.metric_card("Warnings", str(warning_count), "In current view", color="#f59e0b" if warning_count else "#22c55e")

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Render log lines ──────────────────────────────────────────────────────
    if not lines:
        st.info("No log lines found." + (" Try a different filter." if filter_level != "All" else ""))
        return

    # Color-code by level
    colored_lines = []
    for line in reversed(lines):  # newest first
        if "ERROR"   in line.upper() or "CRITICAL" in line.upper():
            colored_lines.append(f'<span style="color:#ef4444">{_escape(line)}</span>')
        elif "WARNING" in line.upper() or "WARN" in line.upper():
            colored_lines.append(f'<span style="color:#f59e0b">{_escape(line)}</span>')
        elif "INFO" in line.upper():
            colored_lines.append(f'<span style="color:#a5f3fc">{_escape(line)}</span>')
        else:
            colored_lines.append(f'<span style="color:#64748b">{_escape(line)}</span>')

    log_html = "\n".join(colored_lines)

    st.markdown(
        f'<div class="log-box">{log_html}</div>',
        unsafe_allow_html=True,
    )

    # ── Auto-refresh ──────────────────────────────────────────────────────────
    if auto_refresh:
        st.markdown(
            '<div style="color:#475569; font-size:.75rem; margin-top:.5rem;">⟳ Auto-refreshing every 3s</div>',
            unsafe_allow_html=True,
        )
        time.sleep(3)
        st.rerun()


def _escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
