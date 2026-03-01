"""
app.py — Entry point. Handles login gate and renders the correct page.
Run with:  streamlit run app.py
"""
import streamlit as st
import api
import components as C

st.set_page_config(
    page_title="YT Live Admin",
    page_icon="🎵",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    [data-testid="stSidebarNav"] { display: none !important; }
    [data-testid="stSidebar"] { min-width: 220px !important; max-width: 220px !important; }
    .block-container { padding-top: 1.5rem !important; }
    .stButton > button { border-radius: 6px; font-weight: 600; transition: opacity .15s; }
    .stButton > button:hover { opacity: .85; }
    [data-testid="stDataFrame"] { border-radius: 8px; overflow: hidden; }
    footer { visibility: hidden; }
    #MainMenu { visibility: hidden; }
    header { visibility: hidden; }
    .log-box {
        background: #0f172a; border: 1px solid #1e293b; border-radius: 8px;
        padding: 12px 16px; font-family: 'Courier New', monospace; font-size: .8rem;
        color: #a5f3fc; max-height: 420px; overflow-y: auto;
        line-height: 1.6; white-space: pre-wrap; word-break: break-all;
    }
</style>
""", unsafe_allow_html=True)

if "api_url" not in st.session_state:
    st.session_state["api_url"] = "http://localhost:8000"
if "page" not in st.session_state:
    st.session_state["page"] = "dashboard"


def login_page():
    col1, col2, col3 = st.columns([1, 1.2, 1])
    with col2:
        st.markdown("<br><br>", unsafe_allow_html=True)
        st.markdown("""
            <div style="text-align:center; margin-bottom:2rem;">
                <div style="font-size:2.5rem;">🎵</div>
                <h1 style="color:#f1f5f9; font-size:1.8rem; margin:8px 0 4px;">YT Live Admin</h1>
                <p style="color:#64748b; font-size:.9rem;">24/7 Music Stream Control</p>
            </div>""", unsafe_allow_html=True)
        with st.form("login_form"):
            api_url  = st.text_input("Backend URL", value=st.session_state["api_url"])
            username = st.text_input("Username", placeholder="admin")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Sign In", use_container_width=True, type="primary")
        if submitted:
            st.session_state["api_url"] = api_url.rstrip("/")
            if api.login(username, password):
                st.rerun()


def sidebar():
    with st.sidebar:
        st.markdown("""
            <div style="padding:8px 0 24px; text-align:center;">
                <span style="font-size:1.8rem;">🎵</span>
                <div style="color:#f1f5f9; font-weight:700; font-size:1rem; margin-top:4px;">YT Live Admin</div>
            </div>""", unsafe_allow_html=True)

        for key, (icon, label) in {
            "dashboard": ("📊", "Dashboard"),
            "playlist":  ("🎵", "Playlist"),
            "logs":      ("📋", "Logs"),
            "settings":  ("⚙️",  "Settings"),
        }.items():
            if st.button(f"{icon}  {label}", key=f"nav_{key}", use_container_width=True,
                         type="primary" if st.session_state["page"] == key else "secondary"):
                st.session_state["page"] = key
                st.rerun()

        st.markdown("<br>", unsafe_allow_html=True)
        C.divider()

        health = api.get_health()
        color  = "#22c55e" if health else "#ef4444"
        st.markdown(f'<div style="color:{color}; font-size:.78rem; text-align:center;">'
                    f'● {"Backend online" if health else "Backend offline"}</div>',
                    unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("🚪  Logout", use_container_width=True):
            api.logout()
            st.rerun()


def main():
    if not api.is_logged_in():
        login_page()
        return

    sidebar()

    page = st.session_state.get("page", "dashboard")
    if page == "dashboard":
        from pages import dashboard; dashboard.render()
    elif page == "playlist":
        from pages import playlist; playlist.render()
    elif page == "logs":
        from pages import logs; logs.render()
    elif page == "settings":
        from pages import settings; settings.render()


if __name__ == "__main__":
    main()