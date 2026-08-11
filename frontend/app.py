"""
English Tutor — Streamlit main entry point
Phase 1: Navigation shell only. Page logic lives in pages/.
"""

import streamlit as st

st.set_page_config(
    page_title="English Tutor 🌟",
    page_icon="🌟",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# ── Inject custom CSS ─────────────────────────────────────────────────────────
with open("assets/style.css") as f:
    st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

# ── Session state init ────────────────────────────────────────────────────────
if "user" not in st.session_state:
    st.session_state.user = None

if "current_page" not in st.session_state:
    st.session_state.current_page = "login"

# ── Route to page ─────────────────────────────────────────────────────────────
if st.session_state.user is None:
    # Not logged in → go to login
    import pages._01_login as login_page
    login_page.render()
else:
    # Logged in → show navigation
    page = st.session_state.get("current_page", "dashboard")

    with st.sidebar:
        st.markdown("### 🌟 English Tutor")
        st.markdown(f"👤 **{st.session_state.user.get('display_name', 'Learner')}**")
        st.divider()
        if st.button("🏠 Dashboard",    use_container_width=True): st.session_state.current_page = "dashboard"
        if st.button("🎤 Practice",     use_container_width=True): st.session_state.current_page = "practice"
        if st.button("📚 Edit Dictionary", use_container_width=True): st.session_state.current_page = "admin"
        st.divider()
        if st.button("🚪 Logout",       use_container_width=True):
            st.session_state.user = None
            st.session_state.current_page = "login"
            st.rerun()

    if page == "dashboard":
        import pages._02_dashboard as dashboard
        dashboard.render()
    elif page == "practice":
        import pages._03_practice as practice
        practice.render()
    elif page == "admin":
        import pages._09_admin as admin
        admin.render()
