"""
Practice page — all 8 levels fully implemented.
Uses st.audio_input() (built-in Streamlit 1.36+, zero extra deps).
"""

import json
import os
import sys

import streamlit as st
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import api_client

DATA_DIR = Path(os.path.abspath(__file__)).parent.parent.parent / "data"
PASS_THRESHOLD = int(os.getenv("PASS_THRESHOLD", "80"))

_LEVEL_NAMES = {
    1: "🔤 Alphabet Pronunciation",
    2: "🍎 A for Apple — Words",
    3: "📝 Vocabulary Ladder",
    4: "💬 Simple Sentences",
    5: "📖 Short Stories",
    6: "🎓 Grammar Game",
    7: "✏️ Paragraph Practice",
    8: "🏆 Free Conversation",
}


# ── Data loaders ──────────────────────────────────────────────────────────────

def _load(filename: str, key: str) -> list:
    path = DATA_DIR / filename
    try:
        with open(path) as f:
            return json.load(f)[key]
    except FileNotFoundError:
        st.error(f"Data file not found: {path}")
        return []
    except KeyError as e:
        st.error(f"Missing key {e} in {filename}")
        return []
    except Exception as e:
        st.error(f"Error loading {filename}: {e}")
        return []


def load_alphabets():   return _load("alphabets.json",            "alphabets")
def load_words():       return _load("level2_words.json",         "words")
def load_tiers():       return _load("level3_vocab.json",         "tiers")
def load_sentences():   return _load("sentences.json",            "sentences")
def load_stories():     return _load("stories.json",              "stories")
def load_grammar():     return _load("grammar_rules.json",        "rules")
def load_prompts():     return _load("paragraph_prompts.json",    "prompts")
def load_scenarios():   return _load("conversation_scenarios.json", "scenarios")


# ── Pronunciation assessment ──────────────────────────────────────────────────

def _assess(audio_bytes: bytes, target_text: str, level: int = 1) -> dict | None:
    user    = st.session_state.get("user", {})
    token   = st.session_state.get("token", "")
    user_id = user.get("user_id") or user.get("id")
    result  = api_client.assess_pronunciation(
        audio_bytes=audio_bytes,
        target_text=target_text,
        level=level,
        user_id=user_id if user_id else None,
        token=token,
    )
    return result


# ── TTS "Hear it" button — fetches audio from backend, plays with st.audio() ──

def _hear_button(text: str, key: str, lang: str = "en-US", mode: str = "normal", label: str = None):
    """Fetch synthesised audio from /pronunciation/tts and play it inline."""
    import requests as _req  # noqa: PLC0415

    display_label = label or (f"🔊 {text}" if mode == "syllable" else "🔊 Hear Correct Pronunciation")
    btn_key  = f"hear_btn_{key}"
    play_key = f"hear_audio_{key}"

    if st.button(display_label, key=btn_key, use_container_width=True):
        with st.spinner("Loading..."):
            try:
                resp = _req.get(
                    f"{api_client.BACKEND_URL}/pronunciation/tts",
                    params={"text": text, "lang": lang, "mode": mode},
                    timeout=15,
                )
                if resp.status_code == 200:
                    st.session_state[play_key] = resp.content
                else:
                    st.warning("Could not load audio.")
            except Exception:
                st.warning("Could not reach backend for audio.")

    audio_bytes = st.session_state.get(play_key)
    if audio_bytes:
        st.audio(audio_bytes, format="audio/wav", autoplay=True)


# ── Child-friendly pronunciation guide (replaces IPA reference) ──────────────

def _render_pronunciation_guide(item: dict):
    """
    Show child-friendly pronunciation guide.
    Uses new fields: say_it_like, syllables, stress_syllable, first_sound_hindi, mouth_tip, common_mistake.
    Falls back gracefully to old ipa/sound_like/hindi_hint fields if new fields missing.
    """
    say_it_like    = item.get("say_it_like", item.get("sound_like", ""))
    syllables      = item.get("syllables", [])
    stress_syl     = item.get("stress_syllable", 1)
    first_sound_hi = item.get("first_sound_hindi", "")
    mouth_tip      = item.get("mouth_tip", item.get("hindi_hint", ""))
    common_mistake = item.get("common_mistake", "")

    # Build syllable display: stressed syllable in bold/caps
    syl_display = ""
    if syllables:
        parts = []
        for i, syl in enumerate(syllables, 1):
            if i == stress_syl:
                parts.append(f"<strong style='color:#FFD700; font-size:1.2em'>{syl.upper()}</strong>")
            else:
                parts.append(f"<span style='color:rgba(255,255,255,0.8)'>{syl}</span>")
        syl_display = " · ".join(parts)

    st.markdown(f"""
        <div style='background:rgba(0,0,0,0.25); border-radius:16px;
                    padding:16px 20px; margin-bottom:10px'>
            <div style='color:rgba(255,255,255,0.5); font-size:0.75rem;
                        text-transform:uppercase; letter-spacing:1px; margin-bottom:10px'>
                🗣️ How to say it
            </div>
            {"" if not say_it_like else f'''
            <div style='color:white; font-size:1.3rem; font-weight:700; margin-bottom:8px'>
                Say it like: <span style='color:#56CCF2'>&ldquo;{say_it_like}&rdquo;</span>
            </div>
            '''}
            {"" if not syl_display else f'''
            <div style='margin-bottom:8px; font-size:1.1rem'>
                Syllables: {syl_display}
            </div>
            '''}
            {"" if not first_sound_hi else f'''
            <div style='color:rgba(255,255,255,0.8); font-size:0.95rem; margin-bottom:6px'>
                🔤 First sound like Hindi: <strong style='font-size:1.2rem; color:#FFD700'>{first_sound_hi}</strong>
            </div>
            '''}
        </div>
    """, unsafe_allow_html=True)

    if mouth_tip:
        st.markdown(f"""
            <div class='hindi-hint'>
                👄 <strong>Tip:</strong> {mouth_tip}
            </div>
        """, unsafe_allow_html=True)

    if common_mistake:
        st.markdown(f"""
            <div style='background:rgba(244,67,54,0.15); border-left:3px solid #F44336;
                        border-radius:8px; padding:10px 14px; margin-top:8px;
                        color:rgba(255,255,255,0.9); font-size:0.9rem'>
                ⚠️ {common_mistake}
            </div>
        """, unsafe_allow_html=True)


# ── Score display ─────────────────────────────────────────────────────────────

def _render_score(result: dict, show_completeness: bool = False):
    score   = result.get("phoneme_score", 0) or 0
    scorer  = result.get("scorer_used", "")
    feedback = result.get("feedback_text", "")

    if score >= 80:
        color, stars, emoji = "#4CAF50", "⭐⭐⭐", "🎉"
    elif score >= 60:
        color, stars, emoji = "#FF9800", "⭐⭐", "👍"
    else:
        color, stars, emoji = "#F44336", "⭐", "💪"

    xp = max(20, round(score * 0.15))

    st.markdown(f"""
        <div style='text-align:center; background:rgba(0,0,0,0.3);
                    border-radius:20px; padding:24px; margin-top:16px'>
            <div style='font-size:3rem; font-weight:900; color:{color}'>{score:.0f}%</div>
            <div style='font-size:1.8rem; margin:8px 0'>{stars}</div>
            <div style='font-size:2rem'>{emoji}</div>
            <div style='color:#FFD700; font-size:1rem; font-weight:700; margin-top:6px'>
                ⭐ +{xp} XP earned!
            </div>
            <div style='color:rgba(255,255,255,0.5); font-size:0.75rem; margin-top:4px'>
                scored by {scorer}
            </div>
        </div>
    """, unsafe_allow_html=True)

    if show_completeness:
        comp = result.get("completeness", 0) or 0
        st.markdown(f"""
            <div style='text-align:center; margin-top:8px; color:rgba(255,255,255,0.8)'>
                📝 Completeness: <strong>{comp:.0f}%</strong>
                {"✅" if comp >= 85 else "⚠️ Say all the words!"}
            </div>
        """, unsafe_allow_html=True)

    if feedback:
        st.markdown(f"""
            <div class='hindi-hint' style='margin-top:12px'>
                🤖 <strong>Tara says:</strong> {feedback}
            </div>
        """, unsafe_allow_html=True)

    phonemes = result.get("phoneme_detail", [])
    if phonemes:
        # IPA to English char mapping (same as backend, for display only)
        _IPA_DISPLAY = {
            "æ":"a","eɪ":"a","ɪ":"i","iː":"ee","ʌ":"u","uː":"oo",
            "ɒ":"o","oʊ":"o","aɪ":"i","aʊ":"ou","ð":"th","θ":"th",
            "v":"v","w":"w","ŋ":"ng","ʃ":"sh","dʒ":"j","tʃ":"ch",
            "r":"r","f":"f","z":"z","l":"l","n":"n","m":"m",
            "p":"p","b":"b","t":"t","d":"d","k":"k","g":"g","s":"s","h":"h",
        }
        _IPA_HINDI = {
            "æ":"ऐ","eɪ":"ए","ɪ":"इ","iː":"ई","ʌ":"अ","uː":"ऊ",
            "ɒ":"ऑ","oʊ":"ओ","ð":"द","θ":"थ","v":"व","w":"व",
            "ŋ":"ङ","ʃ":"श","dʒ":"ज","r":"र","f":"फ","z":"ज़",
        }
        st.markdown("<br>**How did each sound go?**", unsafe_allow_html=True)
        cols = st.columns(min(len(phonemes), 6))
        for i, ph in enumerate(phonemes[:6]):
            ph_ipa   = ph.get("phoneme", "")
            ph_score = ph.get("score", 0)
            ph_color = "#4CAF50" if ph_score >= 80 else "#FF9800" if ph_score >= 60 else "#F44336"
            ph_emoji = "✅" if ph_score >= 80 else "👍" if ph_score >= 60 else "⚠️"
            # Show English char, fallback to IPA if unknown
            display_char = _IPA_DISPLAY.get(ph_ipa, ph_ipa)
            hindi_sound  = _IPA_HINDI.get(ph_ipa, "")
            hindi_div = f"<div style='font-size:0.8rem; color:rgba(255,255,255,0.6)'>{hindi_sound}</div>" if hindi_sound else ""
            with cols[i % len(cols)]:
                st.markdown(f"""
                    <div style='text-align:center; background:rgba(0,0,0,0.2);
                                border-radius:12px; padding:8px'>
                        <div style='font-size:1.2rem; font-weight:700; color:white'>
                            &quot;{display_char}&quot;
                        </div>
                        {hindi_div}
                        <div style='font-size:0.9rem; font-weight:700; color:{ph_color}'>
                            {ph_score:.0f}% {ph_emoji}
                        </div>
                    </div>
                """, unsafe_allow_html=True)


# ── Shared mic + score block ──────────────────────────────────────────────────

def _mic_and_score(target_text: str, level: int, mic_key: str,
                   show_completeness: bool = False):
    """Renders mic input, playback, check button, and score. Returns result or None."""
    st.markdown(
        "<div style='text-align:center; color:rgba(255,255,255,0.8); "
        "font-size:1rem; margin-bottom:8px'>🎤 Record yourself, then tap ⏹ to stop</div>",
        unsafe_allow_html=True,
    )
    audio_value = st.audio_input(label=f"Say: **{target_text}**", key=mic_key)

    if audio_value is not None:
        st.audio(audio_value, format="audio/wav")
        if st.button("📊 Check My Pronunciation", type="primary",
                     use_container_width=True, key=f"chk_{mic_key}"):
            with st.spinner("Tara is listening..."):
                result = _assess(audio_value.getvalue(), target_text, level)
            if result:
                st.session_state[f"score_{mic_key}"] = result
            else:
                st.error("⚠️ Could not reach the scoring server. "
                         "Check that the backend is running and try again.")

    result = st.session_state.get(f"score_{mic_key}")
    if result:
        _render_score(result, show_completeness=show_completeness)
    return result


# ── Navigation helpers ────────────────────────────────────────────────────────

def _nav_buttons(idx: int, total: int, idx_key: str):
    st.markdown("<br>", unsafe_allow_html=True)
    col_prev, col_next = st.columns(2)
    with col_prev:
        if idx > 0:
            if st.button("⬅ Prev", use_container_width=True, key=f"prev_{idx_key}"):
                st.session_state[idx_key] = idx - 1
                # clear stale score
                for k in list(st.session_state.keys()):
                    if k.startswith("score_"):
                        del st.session_state[k]
                st.rerun()
    with col_next:
        if idx < total - 1:
            if st.button("Next ➡", use_container_width=True, key=f"next_{idx_key}"):
                st.session_state[idx_key] = idx + 1
                for k in list(st.session_state.keys()):
                    if k.startswith("score_"):
                        del st.session_state[k]
                st.rerun()


def _progress_dots(idx: int, total: int):
    dots = "".join(
        "🔵 " if i == idx else "✅ " if i < idx else "⚪ "
        for i in range(total)
    )
    st.markdown(f"<div style='text-align:center; letter-spacing:2px'>{dots}</div>",
                unsafe_allow_html=True)
    st.markdown(
        f"<div style='text-align:center; color:rgba(255,255,255,0.7); margin-top:6px'>"
        f"{idx + 1} / {total}</div>", unsafe_allow_html=True)


# ── LEVEL 1 — Alphabets ───────────────────────────────────────────────────────

def _render_alphabet_practice():
    alphabets = load_alphabets()
    if not alphabets:
        st.error("alphabets.json not found.")
        return

    idx  = st.session_state.get("alpha_idx", 0)
    item = alphabets[idx]

    st.markdown(f"""
        <div class='alphabet-card'>{item['letter']}</div>
        <div style='text-align:center; color:white; margin-top:16px'>
            <span style='font-size:1.4rem; font-weight:700'>"{item['example_word']}"</span>
            <span style='font-size:2rem; margin-left:8px'>{item['example_image']}</span>
        </div>
        <div style='text-align:center; color:rgba(255,255,255,0.7); margin-top:4px'>
            IPA: <code style='background:rgba(0,0,0,0.3); padding:2px 8px; border-radius:8px'>
                {item['ipa']}
            </code>
        </div>
    """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    _render_pronunciation_guide(item)
    # Syllable-by-syllable hear buttons
    syllables = item.get("syllables", [])
    if syllables:
        st.markdown("<div style='text-align:center; color:rgba(255,255,255,0.7); font-size:0.85rem; margin:6px 0'>Listen syllable by syllable:</div>", unsafe_allow_html=True)
        syl_cols = st.columns(len(syllables) + 1)
        for si, syl in enumerate(syllables):
            with syl_cols[si]:
                _hear_button(syl, key=f"hear_syl_{idx}_{si}", lang="en-US", mode="syllable")
        with syl_cols[-1]:
            _hear_button(item["example_word"], key=f"hear_alpha_slow_{idx}", lang="en-US")
    else:
        _hear_button(item["example_word"], key=f"hear_alpha_{idx}")
    st.markdown("<br>", unsafe_allow_html=True)
    _mic_and_score(item["example_word"], level=1, mic_key=f"alpha_{idx}")
    _nav_buttons(idx, len(alphabets), "alpha_idx")
    st.markdown("<br>", unsafe_allow_html=True)
    _progress_dots(idx, len(alphabets))


# ── LEVEL 2 — A for Apple Words ───────────────────────────────────────────────

def _render_word_practice():
    words = load_words()
    if not words:
        st.error("level2_words.json not found.")
        return

    idx  = st.session_state.get("word_idx", 0)
    item = words[idx]

    st.markdown(f"""
        <div class='alphabet-card' style='font-size:2.5rem'>{item['word']}</div>
        <div style='text-align:center; color:white; margin-top:16px'>
            <span style='font-size:2.5rem'>{item['image']}</span>
        </div>
        <div style='text-align:center; color:rgba(255,255,255,0.8); margin-top:8px;
                    font-size:1.1rem'>
            <strong>{item['hindi']}</strong> = {item['word']}
        </div>
    """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    _render_pronunciation_guide(item)
    # Syllable-by-syllable hear buttons
    syllables = item.get("syllables", [])
    if syllables:
        st.markdown("<div style='text-align:center; color:rgba(255,255,255,0.7); font-size:0.85rem; margin:6px 0'>Listen syllable by syllable:</div>", unsafe_allow_html=True)
        syl_cols = st.columns(len(syllables) + 1)
        for si, syl in enumerate(syllables):
            with syl_cols[si]:
                _hear_button(syl, key=f"hear_syl_{idx}_{si}", lang="en-US", mode="syllable")
        with syl_cols[-1]:
            _hear_button(item["word"], key=f"hear_word_slow_{idx}", lang="en-US")
    else:
        _hear_button(item["word"], key=f"hear_word_{idx}")
    st.markdown("<br>", unsafe_allow_html=True)
    _mic_and_score(item["word"], level=2, mic_key=f"word_{idx}")
    _nav_buttons(idx, len(words), "word_idx")
    st.markdown("<br>", unsafe_allow_html=True)
    _progress_dots(idx, len(words))


# ── LEVEL 3 — Vocabulary Ladder ───────────────────────────────────────────────

def _render_vocab_practice():
    tiers = load_tiers()
    if not tiers:
        st.error("level3_vocab.json not found.")
        return

    tier_idx = st.session_state.get("l3_tier", 0)
    word_idx = st.session_state.get("l3_word_idx", 0)

    # Tier navigation
    tier_labels = [f"{t['label']}" for t in tiers]
    tier_icons  = ["🏃", "👨‍👩‍👧", "🎨", "🔢"]

    cols = st.columns(len(tiers))
    for i, (col, label) in enumerate(zip(cols, tier_labels)):
        with col:
            icon = tier_icons[i] if i < len(tier_icons) else "📚"
            is_active = (i == tier_idx)
            style = ("background:rgba(255,255,255,0.25); border:2px solid white;"
                     if is_active else "background:rgba(0,0,0,0.2); border:2px solid transparent;")
            if st.button(f"{icon} {label}", key=f"tier_{i}",
                         use_container_width=True):
                st.session_state.l3_tier     = i
                st.session_state.l3_word_idx = 0
                for k in list(st.session_state.keys()):
                    if k.startswith("score_"):
                        del st.session_state[k]
                st.rerun()

    st.markdown("<br>", unsafe_allow_html=True)

    tier  = tiers[tier_idx]
    words = tier["words"]
    if word_idx >= len(words):
        word_idx = 0
        st.session_state.l3_word_idx = 0

    item = words[word_idx]

    # Word card
    st.markdown(f"""
        <div class='alphabet-card' style='font-size:2.5rem'>{item['word']}</div>
        <div style='text-align:center; color:white; margin-top:12px; font-size:2rem'>
            {item['image']}
        </div>
    """, unsafe_allow_html=True)

    # Example sentence card
    st.markdown(f"""
        <div style='background:rgba(255,255,255,0.1); border-radius:16px;
                    padding:16px; margin-top:12px; text-align:center'>
            <div style='color:rgba(255,255,255,0.6); font-size:0.8rem; margin-bottom:4px'>
                Example sentence
            </div>
            <div style='color:white; font-size:1.2rem; font-weight:600'>
                "{item['sentence']}"
            </div>
            <div style='color:rgba(255,255,255,0.6); font-size:0.9rem; margin-top:6px'>
                {item['hindi']}
            </div>
        </div>
    """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    _render_pronunciation_guide(item)
    st.markdown("<br>", unsafe_allow_html=True)

    _hear_button(item["word"], key=f"hear_vocab_{tier_idx}_{word_idx}")
    st.info("💡 Say just the **word** — not the full sentence")
    _mic_and_score(item["word"], level=3, mic_key=f"vocab_{tier_idx}_{word_idx}")

    # Navigation within tier
    _nav_buttons(word_idx, len(words), "l3_word_idx")
    st.markdown("<br>", unsafe_allow_html=True)
    _progress_dots(word_idx, len(words))


# ── LEVEL 4 — Simple Sentences ────────────────────────────────────────────────

def _render_sentence_practice():
    sentences = load_sentences()
    if not sentences:
        st.error("sentences.json not found.")
        return

    idx  = st.session_state.get("sent_idx", 0)
    item = sentences[idx]

    # Sentence card
    st.markdown(f"""
        <div style='background:rgba(0,0,0,0.25); border-radius:20px;
                    padding:24px; text-align:center; margin-bottom:12px'>
            <div style='font-size:0.8rem; color:rgba(255,255,255,0.5);
                        text-transform:uppercase; margin-bottom:8px'>
                {item['image']}  {item.get('theme','').title()}  · Difficulty {'★' * item.get('difficulty',1)}
            </div>
            <div style='font-size:1.6rem; font-weight:700; color:white; line-height:1.5'>
                "{item['text']}"
            </div>
            <div style='margin-top:10px; color:rgba(255,255,255,0.6); font-size:0.9rem'>
                {item.get('hindi_hint','') }
            </div>
        </div>
    """, unsafe_allow_html=True)

    # Word chips
    word_html = " ".join(
        f"<span style='display:inline-block; background:rgba(255,255,255,0.15); "
        f"border-radius:20px; padding:4px 12px; margin:3px; font-size:0.9rem; color:white'>"
        f"{w}</span>"
        for w in item["text"].replace(".", "").replace(",", "").split()
    )
    st.markdown(
        f"<div style='text-align:center; margin:8px 0'>{word_html}</div>",
        unsafe_allow_html=True,
    )

    _hear_button(item["text"], key=f"hear_sent_{idx}")
    st.markdown("<br>", unsafe_allow_html=True)
    _mic_and_score(item["text"], level=4, mic_key=f"sent_{idx}",
                   show_completeness=True)
    _nav_buttons(idx, len(sentences), "sent_idx")
    st.markdown("<br>", unsafe_allow_html=True)
    _progress_dots(idx, len(sentences))


# ── LEVEL 5 — Short Stories (read full story at once) ─────────────────────────

def _render_punctuation_lessons():
    """Punctuation lesson viewer for Level 5 - Reading Rules tab."""
    lessons = _load("punctuation_lessons.json", "lessons")
    if not lessons:
        st.info("Punctuation lessons coming soon!")
        return

    lesson_idx = st.session_state.get("punct_idx", 0)

    # Lesson selector row
    lesson_names = [f"{l['emoji']} {l['name']}" for l in lessons]
    cols = st.columns(len(lessons))
    for i, (col, name) in enumerate(zip(cols, lesson_names)):
        with col:
            is_active = (i == lesson_idx)
            if st.button(name, key=f"punct_tab_{i}",
                         type="primary" if is_active else "secondary",
                         use_container_width=True):
                st.session_state.punct_idx = i
                st.rerun()

    st.markdown("<br>", unsafe_allow_html=True)
    lesson = lessons[lesson_idx]

    # Big symbol display
    st.markdown(f"""
        <div style='text-align:center; padding:16px 0'>
            <div style='font-size:5rem'>{lesson['emoji']}</div>
            <div style='color:#FFD700; font-size:3rem; font-weight:900;
                        font-family:monospace; margin:8px 0'>{lesson['symbol']}</div>
            <div style='color:white; font-size:1.4rem; font-weight:700'>{lesson['name']}</div>
            <div style='color:rgba(255,255,255,0.6); font-size:1rem'>{lesson.get('hindi_name','')}</div>
        </div>
    """, unsafe_allow_html=True)

    # Rule
    st.markdown(f"""
        <div style='background:rgba(255,255,255,0.1); border-radius:16px;
                    padding:16px; margin:12px 0; text-align:center'>
            <div style='color:white; font-size:1.1rem; font-weight:600'>
                {lesson.get('rule','')}
            </div>
            <div style='color:rgba(255,255,255,0.6); font-size:0.95rem; margin-top:6px;
                        font-style:italic'>
                {lesson.get('hindi_rule','')}
            </div>
        </div>
    """, unsafe_allow_html=True)

    st.markdown(f"<div style='color:rgba(255,255,255,0.7); text-align:center; margin:8px 0'>{lesson.get('instruction','')}</div>", unsafe_allow_html=True)

    # Practice sentences
    practice = lesson.get("practice_sentences", [])
    if practice:
        for pi, sent in enumerate(practice):
            text  = sent if isinstance(sent, str) else sent.get("text", "")
            hindi = "" if isinstance(sent, str) else sent.get("hindi_context", "")

            hindi_div = f"<div style='color:rgba(255,255,255,0.5); font-size:0.9rem; font-style:italic; margin-top:-6px; margin-bottom:8px'>{hindi}</div>" if hindi else ""
            st.markdown(f"""
                <div style='background:rgba(255,255,255,0.08); border-radius:12px;
                            padding:16px; margin:10px 0; font-family:Georgia,serif;
                            font-size:1.15rem; color:white; line-height:1.8'>
                    {text}
                </div>
                {hindi_div}
            """, unsafe_allow_html=True)

            col1, col2 = st.columns(2)
            with col1:
                _hear_button(text, key=f"hear_punct_{lesson_idx}_{pi}", mode="slow",
                             label="🔊 Hear it read")
            with col2:
                _mic_and_score(text, level=5, mic_key=f"punct_{lesson_idx}_{pi}",
                               show_completeness=True)


def _render_story_tab():
    stories = load_stories()
    if not stories:
        st.error("stories.json not found.")
        return

    story_idx = st.session_state.get("story_idx", None)

    # ── Story selector ────────────────────────────────────────────────────────
    if story_idx is None:
        st.markdown("### 📚 Choose a Story")
        cols = st.columns(2)
        for i, story in enumerate(stories):
            with cols[i % 2]:
                diff_stars = "★" * story.get("difficulty", 1)
                n_sents    = story.get("sentence_count", len(story.get("sentences", [])))
                if st.button(
                    f"{story['image']} {story['title']}\n{diff_stars} · {n_sents} sentences",
                    use_container_width=True,
                    key=f"story_sel_{i}",
                ):
                    st.session_state.story_idx = i
                    # clear old scores
                    for k in list(st.session_state.keys()):
                        if k.startswith("score_"):
                            del st.session_state[k]
                    st.rerun()
        return

    # ── Story reader ──────────────────────────────────────────────────────────
    story = stories[story_idx]
    sents = story["sentences"]

    # Build full story text (all sentences joined)
    full_text = " ".join(s["text"] for s in sents)

    # Story header
    st.markdown(f"""
        <div style='text-align:center; margin-bottom:16px'>
            <span style='font-size:2.5rem'>{story['image']}</span>
            <h3 style='color:white; margin:4px 0'>{story['title']}</h3>
            <div style='color:rgba(255,255,255,0.6); font-size:0.85rem'>
                {len(sents)} sentences · Difficulty {"★" * story.get("difficulty",1)}
            </div>
        </div>
    """, unsafe_allow_html=True)

    # ── Full story text display — one sentence per row, native Streamlit ────────
    with st.container():
        st.markdown(
            "<div style='background:rgba(255,255,255,0.08); border-radius:20px; "
            "padding:16px 20px; border-left:4px solid rgba(255,255,255,0.2); "
            "margin-bottom:12px'></div>",
            unsafe_allow_html=True,
        )
        for i, s in enumerate(sents, 1):
            st.markdown(
                f"**{i}.** {s['text']}",
            )
            if s.get("hindi_context"):
                st.caption(f"*{s['hindi_context']}*")

    # ── Hear the story button ─────────────────────────────────────────────────
    _hear_button(full_text, key=f"hear_story_{story_idx}")

    st.markdown("""
        <div style='text-align:center; color:rgba(255,255,255,0.7);
                    font-size:0.95rem; margin:12px 0'>
            📖 Read the <strong>full story above</strong> aloud, then record yourself below
        </div>
    """, unsafe_allow_html=True)

    # ── Single recording for entire story ─────────────────────────────────────
    audio_value = st.audio_input(
        label="🎤 Read the complete story",
        key=f"mic_story_{story_idx}",
    )

    if audio_value is not None:
        st.audio(audio_value, format="audio/wav")
        if st.button("📊 Evaluate My Reading", type="primary",
                     use_container_width=True, key=f"chk_story_{story_idx}"):
            with st.spinner("Tara is reading along with you..."):
                result = _assess(audio_value.getvalue(), full_text, level=5)
            if result:
                st.session_state[f"score_story_full_{story_idx}"] = result
            else:
                st.error("⚠️ Could not reach scoring server. Check the backend is running.")

    # ── Show evaluation result ────────────────────────────────────────────────
    result = st.session_state.get(f"score_story_full_{story_idx}")
    if result:
        score = result.get("phoneme_score", 0) or 0
        comp  = result.get("completeness", 0) or 0
        star_c = "⭐⭐⭐" if score >= 80 else "⭐⭐" if score >= 60 else "⭐"
        xp = max(20, round(score * 0.25))  # stories give more XP

        st.markdown(f"""
            <div style='text-align:center; background:rgba(0,0,0,0.3);
                        border-radius:20px; padding:28px; margin-top:16px'>
                <div style='font-size:3rem; font-weight:900;
                            color:{"#4CAF50" if score>=80 else "#FF9800" if score>=60 else "#F44336"}'>
                    {score:.0f}%
                </div>
                <div style='font-size:1.6rem; margin:6px 0'>{star_c}</div>
                <div style='color:rgba(255,255,255,0.8); margin-top:4px'>
                    📝 Read correctly: <strong>{comp:.0f}%</strong> of the story
                </div>
                <div style='color:#FFD700; font-weight:700; margin-top:6px'>
                    ⭐ +{xp} XP earned!
                </div>
            </div>
        """, unsafe_allow_html=True)

        feedback = result.get("feedback_text", "")
        if feedback:
            st.markdown(f"""
                <div class='hindi-hint' style='margin-top:12px'>
                    🤖 <strong>Tara says:</strong> {feedback}
                </div>
            """, unsafe_allow_html=True)

        # Phoneme breakdown
        phonemes = result.get("phoneme_detail", [])
        if phonemes:
            # Only show weakest phonemes (score < 80)
            weak = [p for p in phonemes if p.get("score", 100) < 80][:8]
            if weak:
                st.markdown("<br>**Phonemes to improve:**", unsafe_allow_html=True)
                cols = st.columns(min(len(weak), 4))
                for i, ph in enumerate(weak):
                    ph_score = ph.get("score", 0)
                    ph_color = "#FF9800" if ph_score >= 60 else "#F44336"
                    with cols[i % len(cols)]:
                        st.markdown(f"""
                            <div style='text-align:center; background:rgba(0,0,0,0.2);
                                        border-radius:12px; padding:8px'>
                                <div style='font-size:1rem; font-family:monospace; color:white'>
                                    /{ph.get("phoneme","")}/
                                </div>
                                <div style='font-size:0.85rem; font-weight:700; color:{ph_color}'>
                                    {ph_score:.0f}%
                                </div>
                            </div>
                        """, unsafe_allow_html=True)

    # ── Navigation ────────────────────────────────────────────────────────────
    st.markdown("<br>", unsafe_allow_html=True)
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🔄 Try Again", use_container_width=True, key="story_retry"):
            st.session_state.pop(f"score_story_full_{story_idx}", None)
            st.rerun()
    with col2:
        if st.button("📚 Other Stories", use_container_width=True, key="story_back"):
            st.session_state.story_idx = None
            st.rerun()


def _render_story_practice():
    """Level 5 entry point — two tabs: Stories and Reading Rules."""
    tab_stories, tab_rules = st.tabs(["📖 Stories", "📍 Reading Rules"])
    with tab_stories:
        _render_story_tab()
    with tab_rules:
        _render_punctuation_lessons()


# ── LEVEL 6 — Grammar Game ────────────────────────────────────────────────────

def _render_grammar_practice():
    rules = load_grammar()
    if not rules:
        st.error("grammar_rules.json not found.")
        return

    rule_idx = st.session_state.get("rule_idx", 0)
    rule     = rules[rule_idx]

    # Rule selector
    st.markdown(f"""
        <div style='background:rgba(0,0,0,0.2); border-radius:16px; padding:16px; margin-bottom:12px'>
            <div style='color:#FFD700; font-size:0.8rem; text-transform:uppercase; margin-bottom:4px'>
                Grammar Rule {rule_idx + 1} of {len(rules)}
            </div>
            <div style='color:white; font-size:1.2rem; font-weight:700'>{rule['label']}</div>
            <div style='color:rgba(255,255,255,0.7); margin-top:6px; font-size:0.95rem'>
                Example: <em>"{rule['example']}"</em>
            </div>
            <div class='hindi-hint' style='margin-top:8px; font-size:0.85rem'>
                💡 {rule['hindi_note']}
            </div>
        </div>
    """, unsafe_allow_html=True)

    # Word bank + slots
    slots     = rule.get("slots", ["subject", "verb", "object"])
    word_bank = rule.get("word_bank", {})

    # Init slot selections
    for slot in slots:
        if f"slot_{rule_idx}_{slot}" not in st.session_state:
            st.session_state[f"slot_{rule_idx}_{slot}"] = None

    # Display slots
    st.markdown("#### Build the sentence:")
    slot_cols = st.columns(len(slots))
    slot_display = []
    for col, slot in zip(slot_cols, slots):
        with col:
            val = st.session_state.get(f"slot_{rule_idx}_{slot}")
            st.markdown(f"""
                <div style='text-align:center; padding:8px; min-height:50px;
                            background:{"rgba(255,255,255,0.15)" if val else "rgba(0,0,0,0.2)"};
                            border:2px {"solid white" if val else "dashed rgba(255,255,255,0.3)"};
                            border-radius:12px; color:white; font-weight:600'>
                    {val or f"[ {slot} ]"}
                </div>
            """, unsafe_allow_html=True)
            slot_display.append(val)

    # Word bank buttons
    st.markdown("<br>**Pick words:**", unsafe_allow_html=True)
    for slot in slots:
        options = word_bank.get(slot, [])
        st.markdown(f"<div style='color:rgba(255,255,255,0.6); font-size:0.8rem; margin:4px 0'>{slot.upper()}</div>", unsafe_allow_html=True)
        btn_cols = st.columns(min(len(options), 3))
        for i, opt in enumerate(options):
            with btn_cols[i % 3]:
                is_selected = st.session_state.get(f"slot_{rule_idx}_{slot}") == opt
                if st.button(
                    f"{'✓ ' if is_selected else ''}{opt}",
                    key=f"wb_{rule_idx}_{slot}_{i}",
                    use_container_width=True,
                ):
                    st.session_state[f"slot_{rule_idx}_{slot}"] = opt
                    st.rerun()

    # Hear the example first
    _hear_button(rule["example"], key=f"hear_rule_example_{rule_idx}")

    # Speak it button
    all_filled = all(st.session_state.get(f"slot_{rule_idx}_{s}") for s in slots)
    if all_filled:
        sentence = " ".join(
            st.session_state[f"slot_{rule_idx}_{s}"] for s in slots
        ) + "."
        st.markdown(f"""
            <div style='text-align:center; background:rgba(255,255,255,0.1);
                        border-radius:12px; padding:16px; margin:12px 0'>
                <div style='color:rgba(255,255,255,0.6); font-size:0.8rem'>Your sentence:</div>
                <div style='color:white; font-size:1.4rem; font-weight:700'>"{sentence}"</div>
            </div>
        """, unsafe_allow_html=True)
        _hear_button(sentence, key=f"hear_grammar_sentence_{rule_idx}")
        st.markdown("<br>", unsafe_allow_html=True)
        _mic_and_score(sentence, level=6, mic_key=f"grammar_{rule_idx}")

    # Reset + nav
    st.markdown("<br>", unsafe_allow_html=True)
    col_reset, col_prev, col_next = st.columns(3)
    with col_reset:
        if st.button("🔄 Reset", use_container_width=True):
            for slot in slots:
                st.session_state.pop(f"slot_{rule_idx}_{slot}", None)
            st.session_state.pop(f"score_grammar_{rule_idx}", None)
            st.rerun()
    with col_prev:
        if rule_idx > 0:
            if st.button("⬅ Prev Rule", use_container_width=True):
                st.session_state.rule_idx = rule_idx - 1
                st.rerun()
    with col_next:
        if rule_idx < len(rules) - 1:
            if st.button("Next Rule ➡", use_container_width=True):
                st.session_state.rule_idx = rule_idx + 1
                st.rerun()

    st.markdown("<br>", unsafe_allow_html=True)
    _progress_dots(rule_idx, len(rules))


# ── LEVEL 7 — Paragraph Practice ─────────────────────────────────────────────

def _render_paragraph_practice():
    prompts = load_prompts()
    if not prompts:
        st.error("paragraph_prompts.json not found.")
        return

    idx  = st.session_state.get("para_idx", 0)
    item = prompts[idx]

    st.markdown(f"""
        <div style='background:rgba(0,0,0,0.25); border-radius:20px;
                    padding:24px; margin-bottom:16px; text-align:center'>
            <div style='font-size:3rem'>{item['image']}</div>
            <div style='color:white; font-size:1.3rem; font-weight:700; margin-top:8px'>
                {item['prompt']}
            </div>
            <div style='color:rgba(255,255,255,0.6); font-size:1rem; margin-top:8px;
                        font-style:italic'>
                {item['hindi_prompt']}
            </div>
            <div style='color:rgba(255,255,255,0.5); font-size:0.85rem; margin-top:8px'>
                Speak {item.get('min_sentences',3)}–{item.get('max_sentences',5)} sentences
            </div>
        </div>
    """, unsafe_allow_html=True)

    st.markdown(f"""
        <div class='hindi-hint'>
            📝 Sample answer: <em>"{item.get('sample_answer','')}"</em>
        </div>
    """, unsafe_allow_html=True)

    _hear_button(item.get("sample_answer", item["prompt"]), key=f"hear_para_{idx}")
    st.markdown("<br>", unsafe_allow_html=True)
    _mic_and_score(item["prompt"], level=7, mic_key=f"para_{idx}")
    _nav_buttons(idx, len(prompts), "para_idx")
    st.markdown("<br>", unsafe_allow_html=True)
    _progress_dots(idx, len(prompts))


# ── LEVEL 8 — Free Conversation ───────────────────────────────────────────────

def _render_conversation_practice():
    scenarios = load_scenarios()
    if not scenarios:
        st.error("conversation_scenarios.json not found.")
        return

    sc_idx = st.session_state.get("conv_scenario_idx", None)

    # Scenario selector
    if sc_idx is None:
        st.markdown("### 🗣️ Choose a Conversation")
        cols = st.columns(2)
        for i, sc in enumerate(scenarios):
            with cols[i % 2]:
                if st.button(
                    f"{sc['image']} {sc['title']}",
                    use_container_width=True,
                    key=f"sc_sel_{i}",
                ):
                    st.session_state.conv_scenario_idx = i
                    st.session_state.conv_turn         = 0
                    st.session_state.conv_history      = []
                    st.rerun()
        return

    scenario = scenarios[sc_idx]
    turn     = st.session_state.get("conv_turn", 0)
    history  = st.session_state.get("conv_history", [])

    # Header
    st.markdown(f"""
        <div style='text-align:center; margin-bottom:12px'>
            <span style='font-size:2rem'>{scenario['image']}</span>
            <h3 style='color:white; margin:4px 0'>{scenario['title']}</h3>
            <div style='color:rgba(255,255,255,0.6); font-size:0.85rem'>
                Turn {turn + 1} · Min {scenario.get('min_turns', 5)} turns
            </div>
        </div>
    """, unsafe_allow_html=True)

    # Chat history
    if not history:
        st.markdown(f"""
            <div class='chat-tara'>
                🤖 <strong>Tara:</strong> {scenario['opening']}
            </div>
        """, unsafe_allow_html=True)
        _hear_button(scenario["opening"], key=f"hear_opening_{sc_idx}")
    else:
        for mi, msg in enumerate(history):
            if msg["role"] == "tara":
                st.markdown(f"""
                    <div class='chat-tara'>
                        🤖 <strong>Tara:</strong> {msg['text']}
                    </div>
                """, unsafe_allow_html=True)
                _hear_button(msg["text"], key=f"hear_tara_{sc_idx}_{mi}")
            else:
                score_badge = f" · {msg.get('score', 0):.0f}%" if msg.get("score") else ""
                st.markdown(f"""
                    <div class='chat-child'>
                        🎤 <strong>You</strong>{score_badge}: {msg['text']}
                    </div>
                """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Record child's turn
    audio_value = st.audio_input(
        label="Your turn — say something!",
        key=f"conv_{sc_idx}_{turn}",
    )

    if audio_value is not None:
        st.audio(audio_value, format="audio/wav")
        if st.button("📤 Send", type="primary", use_container_width=True):
            with st.spinner("Tara is thinking..."):
                # Score pronunciation
                score_result = _assess(audio_value.getvalue(), "", level=8)
                transcribed  = score_result.get("transcribed", "...") if score_result else "..."
                phon_score   = score_result.get("phoneme_score", 0) if score_result else 0

                # Add child turn to history
                history.append({
                    "role": "child",
                    "text": transcribed,
                    "score": phon_score,
                })

                # Call conversation API for Tara's response
                try:
                    import requests
                    conv_history_json = __import__("json").dumps(history)
                    resp = requests.post(
                        f"{api_client.BACKEND_URL}/conversation/turn",
                        data={
                            "scenario_id":          scenario["id"],
                            "turn_number":          turn + 1,
                            "conversation_history": conv_history_json,
                            "text_input":           transcribed,
                            "user_id":              (st.session_state.get("user", {}).get("user_id") or 0),
                        },
                        timeout=30,
                    )
                    if resp.status_code == 200:
                        tara_response = resp.json().get("tara_response", "Tell me more!")
                    else:
                        tara_response = "That's interesting! Tell me more."
                except Exception:
                    tara_response = "That's interesting! Tell me more."

                history.append({"role": "tara", "text": tara_response})
                st.session_state.conv_history = history
                st.session_state.conv_turn    = turn + 1
                st.rerun()

    # End conversation
    if turn >= scenario.get("min_turns", 5):
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("🏁 End Conversation", use_container_width=True):
            all_scores = [m.get("score", 0) for m in history if m["role"] == "child"]
            avg = sum(all_scores) / len(all_scores) if all_scores else 0
            st.success(f"Great conversation! Average pronunciation: {avg:.0f}%")
            if st.button("← Back to Scenarios"):
                st.session_state.conv_scenario_idx = None
                st.rerun()

    if st.button("← Back to Scenarios", key="back_sc"):
        st.session_state.conv_scenario_idx = None
        st.rerun()


# ── Main render ───────────────────────────────────────────────────────────────

def render():
    level = st.session_state.get("practice_level", 1)
    title = _LEVEL_NAMES.get(level, f"Level {level} Practice")

    st.markdown(f"""
        <div style='text-align:center; padding: 8px 0 16px'>
            <span class='level-badge'>Level {level}</span>
            <h2 style='color:white; font-weight:800; margin-top:8px'>{title}</h2>
        </div>
    """, unsafe_allow_html=True)

    if   level == 1: _render_alphabet_practice()
    elif level == 2: _render_word_practice()
    elif level == 3: _render_vocab_practice()
    elif level == 4: _render_sentence_practice()
    elif level == 5: _render_story_practice()
    elif level == 6: _render_grammar_practice()
    elif level == 7: _render_paragraph_practice()
    elif level == 8: _render_conversation_practice()
    else:
        st.warning(f"Level {level} not available yet.")

    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("⬅ Back to Dashboard"):
        st.session_state.current_page = "dashboard"
        st.rerun()
