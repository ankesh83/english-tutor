"""
Dashboard — shows progress history and level map.
Phase 2: Real data from backend API with graceful fallback to mock data.
"""

import sys
import os

import streamlit as st

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import api_client


# ── Static level metadata (name, icon, unlock order) ─────────────────────────
_LEVEL_META = [
    {"level": 1, "name": "Alphabets",        "icon": "🔤"},
    {"level": 2, "name": "A for Apple",       "icon": "🍎"},
    {"level": 3, "name": "Words",             "icon": "📝"},
    {"level": 4, "name": "Simple Sentences",  "icon": "💬"},
    {"level": 5, "name": "Short Stories",     "icon": "📖"},
    {"level": 6, "name": "Grammar",           "icon": "🎓"},
    {"level": 7, "name": "Write Sentences",   "icon": "✏️"},
    {"level": 8, "name": "Advanced",          "icon": "🏆"},
]

# Fallback mock progress — used when API is unavailable
_MOCK_PROGRESS = [
    {**m, "score": 0, "unlocked": (m["level"] == 1), "completed": False}
    for m in _LEVEL_META
]


def _build_progress_cards(api_progress: list) -> list:
    """
    Merge static level metadata with API progress data.
    api_progress items are expected to have: level, best_score, unlocked.
    """
    if not api_progress:
        return _MOCK_PROGRESS

    # Build a lookup {level: api_item}
    api_map = {p.get("level"): p for p in api_progress}

    cards = []
    for meta in _LEVEL_META:
        lvl = meta["level"]
        api = api_map.get(lvl, {})
        cards.append({
            "level":     lvl,
            "name":      meta["name"],
            "icon":      meta["icon"],
            "score":     api.get("best_score", 0) or 0,
            "unlocked":  api.get("unlocked", lvl == 1),  # Level 1 always unlocked
            "completed": (api.get("best_score", 0) or 0) >= 80,
        })
    return cards


def render():
    user    = st.session_state.user
    token   = st.session_state.get("token", "")
    user_id = user.get("user_id") or user.get("id")
    name    = user.get("display_name", "Learner")

    # ── Fetch real data (cached 30 s) ─────────────────────────────────────────
    @st.cache_data(ttl=30)
    def fetch_progress(uid, tok):
        return api_client.get_progress(uid, tok) or []

    @st.cache_data(ttl=30)
    def fetch_stats(uid, tok):
        return api_client.get_stats(uid, tok) or {}

    @st.cache_data(ttl=30)
    def fetch_recent(uid, tok):
        return api_client.get_recent_results(uid, tok, limit=5) or []

    # user_id 0 is demo mode — skip API calls
    if user_id:
        progress_data = fetch_progress(user_id, token)
        stats         = fetch_stats(user_id, token)
        recent        = fetch_recent(user_id, token)
    else:
        progress_data, stats, recent = [], {}, []

    # Fallback values
    total_xp    = stats.get("total_xp", user.get("xp", 0))
    streak_days = stats.get("streak_days", 0)
    user_level  = user.get("level", 1)
    xp_next     = max(100, ((total_xp // 100) + 1) * 100)

    # ── Header ────────────────────────────────────────────────────────────────
    st.markdown(f"""
        <div style='text-align:center; padding: 12px 0'>
            <h2 style='color:white; font-weight:800'>Hello, {name}! 👋</h2>
            <p style='color:rgba(255,255,255,0.8)'>Keep practising — every word counts!</p>
        </div>
    """, unsafe_allow_html=True)

    # ── Stats row: XP + streak ────────────────────────────────────────────────
    col_xp, col_streak = st.columns(2)
    with col_xp:
        st.markdown(f"""
            <div style='text-align:center; background:rgba(0,0,0,0.2);
                        border-radius:16px; padding:16px'>
                <div class='xp-display'>{total_xp}</div>
                <div style='color:rgba(255,255,255,0.7); font-size:0.9rem; margin-top:4px'>
                    ⭐ Total XP
                </div>
            </div>
        """, unsafe_allow_html=True)
    with col_streak:
        st.markdown(f"""
            <div style='text-align:center; background:rgba(0,0,0,0.2);
                        border-radius:16px; padding:16px'>
                <div class='streak-display'>🔥 {streak_days} day{'s' if streak_days != 1 else ''}</div>
                <div style='color:rgba(255,255,255,0.7); font-size:0.9rem; margin-top:4px'>
                    Streak
                </div>
            </div>
        """, unsafe_allow_html=True)

    # ── XP progress bar ───────────────────────────────────────────────────────
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(f"⭐ **{total_xp} XP** — Level {user_level}")
    st.progress(min(total_xp / xp_next, 1.0))
    st.markdown("<br>", unsafe_allow_html=True)

    # ── Level map ─────────────────────────────────────────────────────────────
    st.markdown("### 🗺️ Your Learning Journey")
    st.markdown("---")

    progress_cards = _build_progress_cards(progress_data)

    for item in progress_cards:
        locked = not item["unlocked"]
        col_icon, col_info, col_score, col_btn = st.columns([1, 4, 2, 2])

        with col_icon:
            if item["completed"]:
                st.markdown("<div style='font-size:2rem; text-align:center'>✅</div>",
                            unsafe_allow_html=True)
            elif locked:
                st.markdown(
                    f"<div style='font-size:2rem; text-align:center'>{item['icon']}</div>",
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    f"<div style='font-size:2rem; text-align:center'>{item['icon']}</div>",
                    unsafe_allow_html=True,
                )

        with col_info:
            color = "#aaa" if locked else "white"
            st.markdown(
                f"<span style='color:{color}; font-weight:700'>"
                f"Level {item['level']}: {item['name']}</span>",
                unsafe_allow_html=True,
            )

        with col_score:
            score = item["score"] or 0
            if score > 0:
                st.markdown(
                    f"<span style='color:#56CCF2; font-weight:700'>{score:.0f}%</span>",
                    unsafe_allow_html=True,
                )

        with col_btn:
            btn_label = "▶ Start" if not locked else "🔓 Open"
            if st.button(btn_label, key=f"start_lvl_{item['level']}"):
                st.session_state.practice_level = item["level"]
                st.session_state.current_page = "practice"
                st.rerun()

    st.markdown("---")

    # ── Recent practice ───────────────────────────────────────────────────────
    st.markdown("### 📊 Recent Practice")
    if recent:
        for r in recent:
            word  = r.get("target_text", r.get("word", "?"))
            score = r.get("phoneme_score", r.get("score", 0)) or 0
            date  = r.get("created_at", r.get("date", ""))[:10] if r.get("created_at") or r.get("date") else ""
            st.markdown(f"- **{word}** — {score:.0f}% {f'— {date}' if date else ''}")
    else:
        st.markdown("""
            <div style='background:rgba(255,255,255,0.1); border-radius:16px;
                        padding:24px; text-align:center; color:white'>
                <div style='font-size:3rem'>🎤</div>
                <p>No practice yet! Start Level 1 to begin your journey.</p>
            </div>
        """, unsafe_allow_html=True)
