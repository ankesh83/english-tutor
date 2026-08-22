"""
Admin / Dictionary Editor — add, view, and delete curriculum items for any level.
Writes directly to the data/*.json files. No backend required.
"""

import json
import os
import sys
from pathlib import Path

import streamlit as st

DATA_DIR = Path(os.path.abspath(__file__)).parent.parent.parent / "data"

# ── File config per level ─────────────────────────────────────────────────────

_LEVEL_CONFIG = {
    1: {"file": "alphabets.json",             "key": "alphabets",  "label": "Alphabet"},
    2: {"file": "level2_words.json",           "key": "words",      "label": "Word"},
    3: {"file": "level3_vocab.json",           "key": None,         "label": "Vocab Word"},   # nested tiers
    4: {"file": "sentences.json",              "key": "sentences",  "label": "Sentence"},
    5: {"file": "stories.json",                "key": "stories",    "label": "Story"},
    6: {"file": "grammar_rules.json",          "key": "rules",      "label": "Grammar Rule"},
    7: {"file": "paragraph_prompts.json",      "key": "prompts",    "label": "Paragraph Prompt"},
    8: {"file": "conversation_scenarios.json", "key": "scenarios",  "label": "Scenario"},
}

_TIER_LABELS = ["Action Words", "People & Family", "Colors", "Numbers"]


# ── JSON I/O helpers ──────────────────────────────────────────────────────────

def _read(filename: str) -> dict:
    path = DATA_DIR / filename
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


def _write(filename: str, data: dict):
    path = DATA_DIR / filename
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    st.cache_data.clear()


# ── Add-item forms ────────────────────────────────────────────────────────────

def _add_level1(data: dict):
    st.markdown("#### ➕ Add Alphabet")
    with st.form("add_alpha"):
        c1, c2 = st.columns(2)
        letter       = c1.text_input("Letter (A–Z)", max_chars=1).strip().upper()
        ipa          = c2.text_input("IPA (e.g. /eɪ/) — optional")
        sound_like   = st.text_input("Sounds like (e.g. 'ay')")
        hindi_hint   = st.text_input("Hindi hint")
        example_word = st.text_input("Example word (e.g. Apple)")
        example_img  = st.text_input("Emoji image (e.g. 🍎)")
        say_it_like  = st.text_input("🗣️ Say it like (e.g. Ay)", placeholder="Ay")
        mouth_tip    = st.text_input("👄 Mouth tip (Hindi, optional)", placeholder="मुँह खोलो...")
        common_mistake = st.text_input("⚠️ Common mistake to avoid (optional)", placeholder="'ए' नहीं — 'एई' बोलो")
        if st.form_submit_button("Add Alphabet ➕"):
            if not letter:
                st.error("Letter is required.")
                return
            # prevent duplicates
            existing = [a["letter"] for a in data.get("alphabets", [])]
            if letter in existing:
                st.error(f"Letter '{letter}' already exists.")
                return
            item = {"letter": letter, "ipa": ipa, "sound_like": sound_like,
                    "hindi_hint": hindi_hint, "example_word": example_word,
                    "example_image": example_img, "say_it_like": say_it_like,
                    "mouth_tip": mouth_tip, "common_mistake": common_mistake}
            data.setdefault("alphabets", []).append(item)
            _write("alphabets.json", data)
            st.success(f"Added letter {letter}!")
            st.rerun()


def _add_level2(data: dict):
    st.markdown("#### ➕ Add Word")
    with st.form("add_word"):
        c1, c2 = st.columns(2)
        letter     = c1.text_input("Letter (A–Z)", max_chars=1).strip().upper()
        word       = c2.text_input("Word (e.g. Apple)")
        ipa        = st.text_input("IPA (e.g. /ˈæp.əl/) — optional")
        c3, c4 = st.columns(2)
        hindi      = c3.text_input("Hindi translation (e.g. सेब)")
        hindi_hint = c4.text_input("Hindi hint")
        c5, c6 = st.columns(2)
        image      = c5.text_input("Emoji (e.g. 🍎)")
        difficulty = c6.selectbox("Difficulty", [1, 2, 3])
        say_it_like    = st.text_input("🗣️ Say it like (e.g. Ap-ul)", placeholder="Ap-ul")
        syllables_raw  = st.text_input("📝 Syllables (comma-separated, e.g. Ap, ul)", placeholder="Ap, ul")
        c7, c8 = st.columns(2)
        stress_syl     = c7.number_input("💪 Stressed syllable (1st, 2nd...)", min_value=1, max_value=5, value=1)
        first_sound_hi = c8.text_input("🔤 First sound like Hindi letter (e.g. ऐ)", placeholder="ऐ")
        mouth_tip      = st.text_input("👄 Mouth tip (Hindi, optional)", placeholder="मुँह खोलो...")
        common_mistake = st.text_input("⚠️ Common mistake to avoid (optional)", placeholder="'आपल' नहीं — 'ऐपल' बोलो")
        if st.form_submit_button("Add Word ➕"):
            if not word:
                st.error("Word is required.")
                return
            item = {"letter": letter, "word": word, "ipa": ipa, "hindi": hindi,
                    "hindi_hint": hindi_hint, "image": image, "difficulty": difficulty,
                    "say_it_like": say_it_like,
                    "syllables": [s.strip() for s in syllables_raw.split(",") if s.strip()],
                    "stress_syllable": int(stress_syl),
                    "first_sound_hindi": first_sound_hi,
                    "mouth_tip": mouth_tip,
                    "common_mistake": common_mistake}
            data.setdefault("words", []).append(item)
            _write("level2_words.json", data)
            st.success(f"Added word '{word}'!")
            st.rerun()


def _add_level3(data: dict):
    st.markdown("#### ➕ Add Vocabulary Word")
    tiers = data.get("tiers", [])
    tier_labels = [t.get("label", f"Tier {t.get('tier',i+1)}") for i, t in enumerate(tiers)]
    if not tier_labels:
        st.warning("No tiers found in level3_vocab.json.")
        return
    with st.form("add_vocab"):
        tier_choice = st.selectbox("Tier", tier_labels)
        c1, c2 = st.columns(2)
        word    = c1.text_input("Word (e.g. Run)")
        ipa     = c2.text_input("IPA (e.g. /rʌn/)")
        c3, c4 = st.columns(2)
        hindi   = c3.text_input("Hindi (e.g. दौड़ो)")
        image   = c4.text_input("Emoji (e.g. 🏃)")
        sentence = st.text_input("Example sentence (e.g. Run fast!)")
        if st.form_submit_button("Add Vocab Word ➕"):
            if not word:
                st.error("Word is required.")
                return
            item = {"word": word, "ipa": ipa, "hindi": hindi, "sentence": sentence, "image": image}
            tier_idx = tier_labels.index(tier_choice)
            data["tiers"][tier_idx].setdefault("words", []).append(item)
            _write("level3_vocab.json", data)
            st.success(f"Added '{word}' to {tier_choice}!")
            st.rerun()


def _add_level4(data: dict):
    st.markdown("#### ➕ Add Sentence")
    with st.form("add_sent"):
        text       = st.text_input("Sentence text (e.g. The cat sat.)")
        c1, c2 = st.columns(2)
        ipa        = c1.text_input("IPA (optional)")
        hindi_hint = c2.text_input("Hindi hint (optional)")
        c3, c4, c5 = st.columns(3)
        image      = c3.text_input("Emoji (e.g. 🐱)")
        theme      = c4.text_input("Theme (e.g. animals)")
        difficulty = c5.selectbox("Difficulty", [1, 2, 3, 4, 5])
        focus      = st.text_input("Focus phonemes comma-separated (e.g. æ,k)")
        if st.form_submit_button("Add Sentence ➕"):
            if not text:
                st.error("Sentence text is required.")
                return
            sents  = data.get("sentences", [])
            new_id = f"s{len(sents)+1:03d}"
            item   = {"id": new_id, "text": text, "ipa": ipa, "hindi_hint": hindi_hint,
                      "words_used": [], "difficulty": difficulty, "theme": theme,
                      "image": image, "focus_phonemes": [p.strip() for p in focus.split(",") if p.strip()]}
            sents.append(item)
            data["sentences"] = sents
            _write("sentences.json", data)
            st.success(f"Added sentence '{text}'!")
            st.rerun()


def _add_level5(data: dict):
    st.markdown("#### ➕ Add Story")
    with st.form("add_story"):
        c1, c2 = st.columns(2)
        title      = c1.text_input("Story title")
        image      = c2.text_input("Emoji (e.g. 📖)")
        c3, c4 = st.columns(2)
        theme      = c3.text_input("Theme (e.g. animals)")
        difficulty = c4.selectbox("Difficulty", [1, 2, 3])
        st.markdown("**Sentences** — one per line. Prefix with `// ` for Hindi context, e.g.:")
        st.code("Riya sees an apple.\n// रिया एक सेब देखती है।\nShe picks it up.")
        raw = st.text_area("Story sentences", height=200)
        if st.form_submit_button("Add Story ➕"):
            if not title or not raw.strip():
                st.error("Title and sentences are required.")
                return
            lines     = [l.strip() for l in raw.strip().splitlines() if l.strip()]
            sentences = []
            order     = 1
            pending_hindi = ""
            for line in lines:
                if line.startswith("//"):
                    pending_hindi = line[2:].strip()
                else:
                    sentences.append({
                        "order": order,
                        "text": line,
                        "pause_after": "sentence",
                        "focus_word": line.split()[0].rstrip(".,!?"),
                        "hindi_context": pending_hindi,
                    })
                    order += 1
                    pending_hindi = ""
            stories = data.get("stories", [])
            new_id  = f"story_{len(stories)+1:03d}"
            item    = {"id": new_id, "title": title, "image": image, "difficulty": difficulty,
                       "theme": theme, "sentence_count": len(sentences), "sentences": sentences}
            stories.append(item)
            data["stories"] = stories
            _write("stories.json", data)
            st.success(f"Added story '{title}' with {len(sentences)} sentences!")
            st.rerun()


def _add_level6(data: dict):
    st.markdown("#### ➕ Add Grammar Rule")
    with st.form("add_rule"):
        label      = st.text_input("Rule label (e.g. Subject + Verb + Object)")
        example    = st.text_input("Example sentence (e.g. The cat drinks milk.)")
        hindi_note = st.text_area("Hindi note", height=80)
        difficulty = st.selectbox("Difficulty", [1, 2, 3])
        st.markdown("**Word bank** — comma-separated per slot:")
        subjects = st.text_input("Subjects (e.g. The cat, The dog, My mother)")
        verbs    = st.text_input("Verbs (e.g. drinks, eats, sees)")
        objects_ = st.text_input("Objects (e.g. milk, an apple, water)")
        if st.form_submit_button("Add Rule ➕"):
            if not label:
                st.error("Label is required.")
                return
            rules = data.get("rules", [])
            new_id = f"rule_{len(rules)+1:03d}"
            item   = {
                "id": new_id, "label": label, "example": example,
                "hindi_note": hindi_note, "slots": ["subject", "verb", "object"],
                "word_bank": {
                    "subject": [s.strip() for s in subjects.split(",") if s.strip()],
                    "verb":    [v.strip() for v in verbs.split(",")    if v.strip()],
                    "object":  [o.strip() for o in objects_.split(",") if o.strip()],
                },
                "difficulty": difficulty,
            }
            rules.append(item)
            data["rules"] = rules
            _write("grammar_rules.json", data)
            st.success(f"Added rule '{label}'!")
            st.rerun()


def _add_level7(data: dict):
    st.markdown("#### ➕ Add Paragraph Prompt")
    with st.form("add_prompt"):
        c1, c2 = st.columns(2)
        image       = c1.text_input("Emoji (e.g. 🌅)")
        difficulty  = c2.selectbox("Difficulty", [1, 2, 3])
        prompt      = st.text_input("Prompt (English, e.g. Tell me about your morning.)")
        hindi_prompt = st.text_input("Hindi prompt")
        sample      = st.text_area("Sample answer", height=80)
        c3, c4 = st.columns(2)
        min_s = c3.number_input("Min sentences", 1, 10, 3)
        max_s = c4.number_input("Max sentences", 1, 15, 5)
        themes = st.text_input("Expected themes comma-separated (e.g. eat,drink,morning)")
        if st.form_submit_button("Add Prompt ➕"):
            if not prompt:
                st.error("Prompt is required.")
                return
            prompts = data.get("prompts", [])
            new_id  = f"para_{len(prompts)+1:03d}"
            item    = {
                "id": new_id, "prompt": prompt, "hindi_prompt": hindi_prompt,
                "expected_themes": [t.strip() for t in themes.split(",") if t.strip()],
                "sample_answer": sample, "min_sentences": int(min_s),
                "max_sentences": int(max_s), "difficulty": difficulty, "image": image,
            }
            prompts.append(item)
            data["prompts"] = prompts
            _write("paragraph_prompts.json", data)
            st.success(f"Added prompt!")
            st.rerun()


def _add_level8(data: dict):
    st.markdown("#### ➕ Add Conversation Scenario")
    with st.form("add_scenario"):
        c1, c2 = st.columns(2)
        title      = c1.text_input("Title (e.g. At the Market)")
        image      = c2.text_input("Emoji (e.g. 🛒)")
        c3, c4 = st.columns(2)
        theme      = c3.text_input("Theme")
        difficulty = c4.selectbox("Difficulty", [1, 2, 3])
        opening    = st.text_area("Tara's opening message", height=80)
        persona    = st.text_area("Tara's persona instructions", height=100,
                                  value="You are a friendly person named Tara. Speak simple English (Grade 2 level). Ask one question at a time. Encourage warmly.")
        min_turns  = st.number_input("Minimum turns", 3, 20, 5)
        vocab      = st.text_input("Expected vocabulary comma-separated (e.g. apple,mango,red)")
        if st.form_submit_button("Add Scenario ➕"):
            if not title or not opening:
                st.error("Title and opening are required.")
                return
            scenarios = data.get("scenarios", [])
            new_id    = f"conv_{len(scenarios)+1:03d}"
            item      = {
                "id": new_id, "title": title, "image": image, "opening": opening,
                "tara_persona": persona, "min_turns": int(min_turns),
                "difficulty": difficulty, "theme": theme,
                "expected_vocabulary": [v.strip() for v in vocab.split(",") if v.strip()],
            }
            scenarios.append(item)
            data["scenarios"] = scenarios
            _write("conversation_scenarios.json", data)
            st.success(f"Added scenario '{title}'!")
            st.rerun()


_ADD_FORMS = {
    1: _add_level1,
    2: _add_level2,
    3: _add_level3,
    4: _add_level4,
    5: _add_level5,
    6: _add_level6,
    7: _add_level7,
    8: _add_level8,
}


# ── Item viewer / deleter ─────────────────────────────────────────────────────

def _show_items(level: int, data: dict, cfg: dict):
    key = cfg["key"]

    if level == 3:
        # Nested tiers
        for tier in data.get("tiers", []):
            with st.expander(f"📂 {tier['label']} ({len(tier.get('words',[]))} words)"):
                for i, w in enumerate(tier.get("words", [])):
                    col_info, col_del = st.columns([5, 1])
                    with col_info:
                        st.markdown(f"**{w['word']}** {w.get('image','')} — {w.get('ipa','')} — {w.get('hindi','')}")
                    with col_del:
                        if st.button("🗑️", key=f"del3_{tier['tier']}_{i}", help="Delete"):
                            tier["words"].pop(i)
                            _write(cfg["file"], data)
                            st.rerun()
        return

    if level == 5:
        items = data.get("stories", [])
        for i, story in enumerate(items):
            with st.expander(f"{story.get('image','')} {story['title']} ({story.get('sentence_count',0)} sentences)"):
                for s in story.get("sentences", []):
                    st.markdown(f"{s['order']}. {s['text']}")
                    if s.get("hindi_context"):
                        st.markdown(f"   *{s['hindi_context']}*")
                col_del = st.columns([5, 1])[1]
                if col_del.button("🗑️ Delete Story", key=f"del5_{i}"):
                    items.pop(i)
                    data["stories"] = items
                    _write(cfg["file"], data)
                    st.rerun()
        return

    items = data.get(key, [])
    if not items:
        st.info("No items yet.")
        return

    for i, item in enumerate(items):
        col_info, col_del = st.columns([5, 1])
        with col_info:
            if level == 1:
                st.markdown(f"**{item.get('letter','')}** — {item.get('example_word','')} {item.get('example_image','')} — IPA: {item.get('ipa','')}")
            elif level == 2:
                st.markdown(f"**{item.get('word','')}** {item.get('image','')} — {item.get('hindi','')} — IPA: {item.get('ipa','')}")
            elif level == 4:
                st.markdown(f"**{item.get('text','')}** — {item.get('theme','')} D{item.get('difficulty',1)}")
            elif level == 6:
                st.markdown(f"**{item.get('label','')}** — _{item.get('example','')}_")
            elif level == 7:
                st.markdown(f"**{item.get('prompt','')}**")
            elif level == 8:
                st.markdown(f"**{item.get('title','')}** {item.get('image','')} — {item.get('theme','')}")
            else:
                st.json(item)
        with col_del:
            if st.button("🗑️", key=f"del{level}_{i}", help="Delete"):
                items.pop(i)
                data[key] = items
                _write(cfg["file"], data)
                st.rerun()


# ── Main render ───────────────────────────────────────────────────────────────

def render():
    st.markdown("""
        <div style='text-align:center; padding:12px 0 8px'>
            <h2 style='color:white; font-weight:800'>📚 Dictionary Editor</h2>
            <p style='color:rgba(255,255,255,0.7)'>Add, view, and delete items for any level</p>
        </div>
    """, unsafe_allow_html=True)

    level = st.selectbox(
        "Select Level to Edit",
        list(_LEVEL_CONFIG.keys()),
        format_func=lambda l: f"Level {l} — {_LEVEL_CONFIG[l]['label']}s",
    )

    cfg  = _LEVEL_CONFIG[level]
    data = _read(cfg["file"])

    if not data:
        st.error(f"Could not read {cfg['file']}. File may not exist yet.")
        if st.button("Create empty file"):
            base = {"version": "1.0", cfg["key"] or "items": []}
            _write(cfg["file"], base)
            st.rerun()
        return

    tab_add, tab_view = st.tabs(["➕ Add New", "📋 View / Delete"])

    with tab_add:
        form_fn = _ADD_FORMS.get(level)
        if form_fn:
            form_fn(data)

    with tab_view:
        count = 0
        if level == 3:
            for t in data.get("tiers", []):
                count += len(t.get("words", []))
        elif level == 5:
            count = len(data.get("stories", []))
        else:
            count = len(data.get(cfg["key"], []))

        st.markdown(f"**{count} item(s)** in this level")
        _show_items(level, data, cfg)

    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("⬅ Back to Dashboard"):
        st.session_state.current_page = "dashboard"
        st.rerun()
