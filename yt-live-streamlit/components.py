"""
components.py — Reusable UI pieces shared across pages.
"""
import streamlit as st

MOOD_OPTIONS = ["general", "chill", "energetic", "focus", "upbeat", "ambient"]

STATE_CONFIG = {
    "LIVE":       {"dot": "#22c55e", "bg": "#052e16", "border": "#22c55e40", "text": "#22c55e"},
    "IDLE":       {"dot": "#94a3b8", "bg": "#1e293b", "border": "#33415540", "text": "#94a3b8"},
    "ERROR":      {"dot": "#ef4444", "bg": "#2d0a0a", "border": "#ef444440", "text": "#ef4444"},
    "RESTARTING": {"dot": "#f59e0b", "bg": "#2d1f00", "border": "#f59e0b40", "text": "#f59e0b"},
    "STOPPING":   {"dot": "#f97316", "bg": "#2d1200", "border": "#f9731640", "text": "#f97316"},
    "STARTING":   {"dot": "#6366f1", "bg": "#1a1040", "border": "#6366f140", "text": "#6366f1"},
}


def status_badge(state: str):
    cfg  = STATE_CONFIG.get(state, STATE_CONFIG["IDLE"])
    pulse = "animation:pulse 1.5s infinite;" if state == "LIVE" else ""
    # Inline the @keyframes directly in the same tag to guarantee it's parsed
    st.markdown(
        f"""
        <style>
        @keyframes pulse {{
            0%,100% {{ box-shadow: 0 0 0 0 {cfg['dot']}66; }}
            50%      {{ box-shadow: 0 0 0 6px {cfg['dot']}00; }}
        }}
        </style>
        <div style="
            display:inline-flex; align-items:center; gap:10px;
            background:{cfg['bg']}; border:1px solid {cfg['border']};
            border-radius:8px; padding:12px 20px; margin-top:4px;
        ">
            <span style="
                width:11px; height:11px; border-radius:50%;
                background:{cfg['dot']}; display:inline-block; flex-shrink:0;
                {pulse}
            "></span>
            <span style="color:{cfg['text']}; font-weight:700; font-size:1.05rem;
                         letter-spacing:2px;">{state}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def metric_card(label: str, value: str, sub: str = "", color: str = "#6366f1"):
    st.markdown(
        f"""
        <div style="
            background:#1e293b; border:1px solid #334155;
            border-left:3px solid {color}; border-radius:8px; padding:16px 20px;
        ">
            <div style="color:#64748b; font-size:.75rem; text-transform:uppercase;
                        letter-spacing:1px; margin-bottom:4px;">{label}</div>
            <div style="color:#f1f5f9; font-size:1.6rem; font-weight:700;
                        line-height:1.2;">{value}</div>
            {f'<div style="color:#64748b; font-size:.8rem; margin-top:4px;">{sub}</div>' if sub else ''}
        </div>
        """,
        unsafe_allow_html=True,
    )


def now_playing_card(title: str | None, artist: str | None):
    if not title:
        st.markdown("""
            <div style="background:#1e293b; border:1px solid #334155;
                        border-left:3px solid #334155; border-radius:8px; padding:16px 20px;">
                <div style="color:#64748b; font-size:.75rem; text-transform:uppercase;
                            letter-spacing:1px;">Now Playing</div>
                <div style="color:#475569; font-size:1rem; margin-top:6px;">— Nothing playing —</div>
            </div>""", unsafe_allow_html=True)
        return

    artist_html = f'<div style="color:#94a3b8; font-size:.9rem; margin-top:3px;">{artist}</div>' if artist else ""
    st.markdown(
        f"""
        <div style="background:#1a1040; border:1px solid #6366f140;
                    border-left:3px solid #6366f1; border-radius:8px; padding:16px 20px;">
            <div style="color:#6366f1; font-size:.75rem; text-transform:uppercase;
                        letter-spacing:1px; margin-bottom:6px;">♫ Now Playing</div>
            <div style="color:#f1f5f9; font-size:1.2rem; font-weight:600;">{title}</div>
            {artist_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def section_header(title: str, subtitle: str = ""):
    sub_html = f'<p style="color:#64748b; margin:4px 0 0; font-size:.9rem;">{subtitle}</p>' if subtitle else ""
    st.markdown(
        f"""
        <div style="margin-bottom:1.5rem;">
            <h2 style="color:#f1f5f9; margin:0; font-size:1.4rem; font-weight:700;">{title}</h2>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def divider():
    st.markdown(
        '<hr style="border:none; border-top:1px solid #1e293b; margin:1.5rem 0;">',
        unsafe_allow_html=True,
    )


def format_uptime(seconds: float) -> str:
    if not seconds:
        return "—"
    s = int(seconds)
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    if h:
        return f"{h}h {m}m {sec}s"
    if m:
        return f"{m}m {sec}s"
    return f"{sec}s"


def format_duration(seconds: float | None) -> str:
    if not seconds:
        return "—"
    m, s = divmod(int(seconds), 60)
    return f"{m}:{s:02d}"


def format_size(bytes_: int | None) -> str:
    if not bytes_:
        return "—"
    return f"{bytes_ / (1024*1024):.1f} MB"