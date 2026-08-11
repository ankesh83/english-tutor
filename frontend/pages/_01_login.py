"""
Login / Register page — child-friendly UI
Phase 2: Real auth via api_client. Falls back to Demo mode if backend unreachable.
"""

import sys
import os

import streamlit as st

# Ensure frontend/ is on the path when running via `streamlit run app.py`
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import api_client

# Avatar slug mapping
_AVATAR_OPTIONS = ["🐻 Bear", "🦊 Fox", "🐼 Panda", "🦁 Lion", "🐸 Frog", "🦋 Butterfly"]
_AVATAR_SLUGS   = ["bear",    "fox",    "panda",    "lion",    "frog",    "butterfly"]

_DEMO_USER = {
    "id": 0,
    "user_id": 0,
    "username": "demo",
    "display_name": "Demo Learner",
    "access_token": "",
    "level": 1,
    "xp": 0,
    "avatar": "bear",
}


def _set_user(result: dict):
    """Store login result in session_state and navigate to dashboard."""
    # Normalise: some backends return 'id', others 'user_id'
    if "user_id" not in result and "id" in result:
        result["user_id"] = result["id"]
    st.session_state.user = result
    st.session_state.token = result.get("access_token", "")
    st.session_state.current_page = "dashboard"


def render():
    st.markdown("""
        <div style='text-align:center; padding: 20px 0 8px'>
            <div style='font-size:5rem'>🌟</div>
            <h1 style='color:white; font-size:2.4rem; font-weight:800; margin:0'>English Tutor</h1>
            <p style='color:rgba(255,255,255,0.85); font-size:1.1rem; margin-top:6px'>
                Learn English — one word at a time!
            </p>
            <p style='color:rgba(255,255,255,0.7); font-size:1.3rem; margin-top:4px'>
                नमस्ते! 🙏
            </p>
        </div>
    """, unsafe_allow_html=True)

    # ── Card ──────────────────────────────────────────────────────────────────
    with st.container():
        col1, col2, col3 = st.columns([1, 3, 1])
        with col2:
            tab_login, tab_register = st.tabs(["🔐 Login", "✨ New Learner"])

            # ── Login tab ─────────────────────────────────────────────────────
            with tab_login:
                st.markdown("<br>", unsafe_allow_html=True)
                username = st.text_input("👤 Username", placeholder="Your name",     key="login_user")
                password = st.text_input("🔑 Password", type="password",
                                         placeholder="Your password",               key="login_pass")
                st.markdown("<br>", unsafe_allow_html=True)

                if st.button("🚀 Let's Go!", use_container_width=True, type="primary"):
                    if not username or not password:
                        st.error("Please enter your username and password!")
                    else:
                        result, err = api_client.login(username, password)
                        if result:
                            _set_user(result)
                            st.rerun()
                        else:
                            st.error(f"❌ {err}")

                # Demo mode fallback when backend is unreachable
                st.markdown("<br>", unsafe_allow_html=True)
                st.markdown(
                    "<div style='text-align:center; color:rgba(255,255,255,0.5); "
                    "font-size:0.85rem'>— or —</div>",
                    unsafe_allow_html=True,
                )
                st.markdown("<br>", unsafe_allow_html=True)
                if st.button("🎮 Demo Mode (no account needed)",
                             use_container_width=True, key="demo_btn"):
                    _set_user(_DEMO_USER.copy())
                    st.rerun()

            # ── Register tab ──────────────────────────────────────────────────
            with tab_register:
                st.markdown("<br>", unsafe_allow_html=True)
                display_name = st.text_input("😊 Your Name",      placeholder="Arjun / Priya", key="reg_name")
                username     = st.text_input("👤 Choose Username", placeholder="arjun123",      key="reg_user")
                password     = st.text_input("🔑 Choose Password", type="password",             key="reg_pass")
                avatar_sel   = st.selectbox("🐾 Pick your avatar", _AVATAR_OPTIONS)
                avatar_slug  = _AVATAR_SLUGS[_AVATAR_OPTIONS.index(avatar_sel)]
                st.markdown("<br>", unsafe_allow_html=True)

                if st.button("🌟 Create My Account!", use_container_width=True,
                             type="primary", key="register_btn"):
                    if not username or not password or not display_name:
                        st.warning("Please fill in all fields!")
                    elif len(password) < 4:
                        st.warning("Password must be at least 4 characters.")
                    else:
                        result, err = api_client.register(
                            username, display_name, password,
                            avatar=avatar_slug, native_lang="hi",
                        )
                        if result:
                            _set_user(result)
                            st.rerun()
                        else:
                            st.error(f"❌ {err}")
