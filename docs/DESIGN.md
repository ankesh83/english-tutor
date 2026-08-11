# English Tutor App — Technical Design Document

**Version:** 0.1.0  
**Date:** 2026-08-09  
**Author:** System Design  
**Status:** Phase 1 — Starter Kit

---

## 1. Product Vision

An AI-powered, pronunciation-first English learning app for Hindi speakers (and non-native English speakers broadly). The core insight: **most learners are taught wrong pronunciation from day one** — no teacher at home or school can give real-time phoneme-level feedback. This app fills that gap.

**Target users:** Children age 5–14 learning English as a second language.  
**Primary language pair:** Hindi → English (architecture supports any L1).

---

## 2. Learning Curriculum Architecture

The app follows a **sequential, mastery-gated curriculum** — a learner cannot skip to Level 3 without passing Level 2 at ≥80% average pronunciation score.

```
Level 1  → Alphabet Pronunciation       (26 letters, A–Z)
Level 2  → A-for-Apple Words            (26 letter-words, e.g. Apple, Ball, Cat)
Level 3  → Core Vocabulary Ladder       (Tier 1: Actions → Tier 2: People → Tier 3: Colors → Tier 4: Numbers…)
Level 4  → Simple Sentences             (3–5 words, using learned vocabulary only)
Level 5  → Short Stories                (10–15 sentences; comma pause detection, full-stop detection)
Level 6  → Practical Grammar            (Subject/Verb/Object — interactive sentence building, not theory)
Level 7  → Sentence Construction        (Speak or type short paragraphs)
Level 8  → Advanced                     (Reading books, speaking forums, writing essays, free conversation)
```

### 2.1 Sub-level granularity

Each level has sub-levels. For example, Level 3 is broken into tiers (Actions, Family, Colors, Numbers…). Within each tier, difficulty increases from 1 to 5. The `CurriculumItem.difficulty` field controls this.

### 2.2 Pass threshold

Default: **80%** phoneme accuracy average across all items in a sub-level. Configurable via `PASS_THRESHOLD` env var.

### 2.3 Adaptive repetition

If a word is scored below 60%, it is re-queued. SpeechBrain embeddings can cluster "confused phonemes" across sessions to identify systematic weaknesses (e.g., the learner consistently mispronounces /θ/ as /d/). This drives targeted re-practice.

---

## 3. System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        CLIENT LAYER                             │
│  Streamlit Web App (Phase 1–2)  │  React Native Mobile (Phase 3+) │
└─────────────────┬───────────────────────────────────────────────┘
                  │ HTTPS REST + WebSocket (audio streaming)
┌─────────────────▼───────────────────────────────────────────────┐
│                    FastAPI BACKEND (Python)                      │
│                                                                 │
│  /auth/*          User auth (JWT tokens)                        │
│  /users/*         Profile, XP, avatar                          │
│  /curriculum/*    Level definitions, items, unlock status       │
│  /pronunciation/* Submit audio → score response                 │
│  /progress/*      History, streaks, leaderboard                 │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │               SPEECH PIPELINE SERVICE                    │  │
│  │                                                          │  │
│  │  1. Audio ingestion  ──►  soundfile (WAV normalisation)  │  │
│  │  2. Transcription    ──►  Whisper (local, free)          │  │
│  │  3. Reference IPA    ──►  phonemizer + espeak-ng (free)  │  │
│  │  4. Pronunciation    ──►  Azure Speech SDK ◄─ PRIMARY    │  │
│  │     Assessment             (free 5 hrs/month)            │  │
│  │                        OR SpeechBrain ◄─ OFFLINE FALLBACK│  │
│  │  5. LLM Feedback     ──►  OpenAI GPT-4o-mini / Ollama    │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │               CURRICULUM ENGINE                          │  │
│  │  • Loads data/*.json at startup                          │  │
│  │  • Tracks sub-level unlock state per user                │  │
│  │  • Adaptive re-queue logic (score < 60 → retry)          │  │
│  │  • XP calculation + streak tracking                      │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────┬───────────────────────────────────────────────┘
                  │ SQLAlchemy (async)
┌─────────────────▼───────────────────────────────────────────────┐
│              DATABASE LAYER                                     │
│  SQLite (dev / local)  │  PostgreSQL (production / WCNP)        │
│  Tables: users, progress, learning_sessions,                    │
│          practice_results, curriculum_items                     │
└─────────────────────────────────────────────────────────────────┘
```

---

## 4. Speech Pipeline — Deep Dive

### 4.1 Audio Flow

```
User speaks into mic
       │
       ▼
streamlit-webrtc (browser) captures raw PCM
       │
       ▼
WAV blob sent to POST /pronunciation/assess  (multipart/form-data)
       │
       ▼
soundfile normalises to 16kHz mono WAV
       │
       ├──► Whisper transcription (local)
       │         → gives us what they actually said (string)
       │
       ├──► phonemizer + espeak-ng
       │         → converts TARGET text to IPA reference phonemes
       │         → e.g. "apple" → /ˈæp.əl/
       │
       └──► Azure Pronunciation Assessment SDK
                 → sends audio + reference text to Azure
                 → returns JSON: word-level + phoneme-level accuracy
                 → fields: AccuracyScore, FluencyScore, CompletenessScore
                           + per-phoneme: phoneme, score, error_type
```

### 4.2 Azure Pronunciation Assessment — Response Structure

```json
{
  "NBest": [{
    "PronunciationAssessment": {
      "AccuracyScore": 87.0,
      "FluencyScore": 92.0,
      "CompletenessScore": 100.0,
      "PronScore": 89.5
    },
    "Words": [{
      "Word": "apple",
      "PronunciationAssessment": { "AccuracyScore": 82.0, "ErrorType": "None" },
      "Phonemes": [
        { "Phoneme": "æ", "PronunciationAssessment": { "AccuracyScore": 68.0 } },
        { "Phoneme": "p", "PronunciationAssessment": { "AccuracyScore": 95.0 } },
        { "Phoneme": "əl","PronunciationAssessment": { "AccuracyScore": 88.0 } }
      ]
    }]
  }]
}
```

This per-phoneme data is stored in `practice_results.phoneme_detail` (JSONB).

### 4.3 SpeechBrain Fallback

When Azure quota is exhausted (>5 hrs/month) or unavailable:

```python
# Offline pronunciation scoring via SpeechBrain
from speechbrain.pretrained import EncoderClassifier

# 1. Extract embedding from user's audio
# 2. Extract embedding from reference audio (TTS-generated)
# 3. Cosine similarity → 0.0–1.0 score
# 4. Scale to 0–100
```

SpeechBrain is slower and less granular (no per-phoneme data) but completely free and local.

### 4.4 phonemizer — How It Works

```python
from phonemizer import phonemize

# Convert target text to IPA for display/hint
ipa = phonemize("apple", backend="espeak", language="en-us")
# → "ˈæp.əl"

# For Hindi word mapping
hindi_ipa = phonemize("सेब", backend="espeak", language="hi")
# → used to show similarity between Hindi and English phonemes
```

**Requirement:** `espeak-ng` must be installed at OS level:
- macOS: `brew install espeak-ng`
- Ubuntu/Debian: `sudo apt-get install espeak-ng`

---

## 5. Database Schema

### 5.1 Entity Relationship

```
User (1) ──── (N) Progress
User (1) ──── (N) LearningSession
User (1) ──── (N) PracticeResult
LearningSession (1) ──── (N) PracticeResult
CurriculumItem  (standalone — seeded from JSON)
```

### 5.2 Key design decisions

| Decision | Rationale |
|---|---|
| `phoneme_detail` as JSON column | Schema-flexible; Azure response structure may evolve |
| `scorer_used` enum field | Allows A/B testing Azure vs SpeechBrain scoring accuracy |
| `difficulty` on CurriculumItem | Enables adaptive difficulty — skip easy items if mastered |
| `native_lang` on User | Future: load language-specific phoneme confusion matrices |
| `xp_earned` on LearningSession | Gamification; XP = base score × difficulty multiplier |

---

## 6. LLM Integration

### 6.1 Role of the LLM

The LLM does NOT score pronunciation — that is handled by Azure/SpeechBrain with deterministic algorithms. The LLM generates **friendly, contextual feedback text** in simple English (and optionally Hindi).

### 6.2 Prompt design (Phase 2)

```
System: You are a friendly English teacher for children aged 5-12.
        The student is a Hindi speaker learning English pronunciation.
        Keep feedback SHORT (2-3 sentences), encouraging, and simple.
        Always end with a specific tip they can try immediately.

User:   The child tried to say "apple" and got:
        - Overall score: 68%
        - Weak phoneme: /æ/ scored 32% (they said /ɑː/ — like Hindi 'आ')
        - Strong phoneme: /p/ scored 95%

        Generate feedback in English with a Hindi hint.
```

### 6.3 LLM provider selection

| Use case | Recommended |
|---|---|
| Internet available, best quality | OpenAI `gpt-4o-mini` (~$0.002/call) |
| Free, offline, privacy-preserving | Ollama `llama3` or `mistral` (local) |
| Cost optimisation | Cache LLM responses for identical (word, phoneme_error) pairs |

---

## 7. API Contract (Phase 2 — planned)

### POST `/pronunciation/assess`
```
Content-Type: multipart/form-data
Fields:
  audio      : .wav file (16kHz mono)
  target_text: "apple"
  level      : 1
  user_id    : 42

Response 200:
{
  "phoneme_score":    82.3,
  "accuracy_score":  87.0,
  "fluency_score":   92.0,
  "completeness":    100.0,
  "transcribed":     "apple",
  "phoneme_detail":  { ... },
  "scorer_used":     "azure",
  "feedback_text":   "Great try! The letter A sounds like 'aye' not 'aa'. Try saying 'ay-pul'!",
  "passed":          true
}
```

### GET `/users/{id}/progress`
```
Response 200:
{
  "levels": [
    { "level": 1, "unlocked": true,  "best_score": 88.0, "completed": true  },
    { "level": 2, "unlocked": true,  "best_score": 0.0,  "completed": false },
    { "level": 3, "unlocked": false, "best_score": 0.0,  "completed": false }
  ],
  "total_xp": 340,
  "streak_days": 5
}
```

---

## 8. Frontend Architecture

### 8.1 Phase 1 (Streamlit)

```
frontend/
├── app.py              ← entry point, routing, CSS injection
├── pages/
│   ├── _01_login.py    ← login + register tabs
│   ├── _02_dashboard.py← level map + XP + recent history
│   └── _03_practice.py ← alphabet/word card + mic button + score display
└── assets/
    └── style.css       ← child-friendly: rounded, colorful, emoji-heavy
```

### 8.2 Phase 3 (React Native — planned)

The FastAPI backend is **already mobile-ready** (JSON REST + WebSocket). The React Native app will:
- Use `expo-av` for microphone recording
- Send WAV to `/pronunciation/assess`
- Render the same level map + scoring UI natively

### 8.3 Child UI principles

1. **Big tap targets** — minimum 44pt touch area
2. **Emoji everywhere** — visual anchoring for pre-readers
3. **No jargon** — "Tap to Speak" not "Record Utterance"
4. **Immediate visual feedback** — score appears as colored circle in <2s
5. **Stars/XP** — every attempt earns XP, even failures (gamification)
6. **Hindi hints always visible** — bridges the L1 gap
7. **Progress dots** — shows journey, not just a number

---

## 9. Phoneme Confusion Matrix for Hindi Speakers

Common mispronunciations when Hindi speakers learn English:

| English Phoneme | How Hindi speakers say it | IPA difference | App hint |
|---|---|---|---|
| /æ/ (cat, apple)  | /ɑː/ (like Hindi आ) | Short front vowel | "ऐ — मुँह छोटा खोलो" |
| /θ/ (three, think)| /d/ or /t/           | Dental fricative  | "जीभ दाँतों के बीच रखो" |
| /ð/ (the, this)   | /d/                  | Voiced dental     | "जीभ दाँतों के बीच — गुनगुनाते हुए" |
| /v/ (van, very)   | /b/ (bilabial)       | Labiodental       | "ऊपर दाँत होंठ पर रखो" |
| /w/ (water, what) | /v/                  | Different lip shape| "गोल होंठ बनाओ पहले" |
| /r/ (red, right)  | flapped Hindi र       | Retroflex vs rhotic | "जीभ पीछे करो, मत घुमाओ" |
| /z/ (zoo, zero)   | /j/ or /dʒ/          | Voiced sibilant   | "ज़ — मधुमक्खी की आवाज़" |
| /ɪ/ (sit, bit)    | /iː/ (long ई)        | Short vs long     | "छोटी 'इ' — बहुत जल्दी बोलो" |

This matrix is used to:
1. Generate targeted Hindi hints in `alphabets.json` / `level2_words.json`
2. Prioritise which phonemes the LLM feedback emphasises
3. (Phase 3+) Build a personalised confusion profile per user

---

## 10. Gamification Design

| Element | Implementation |
|---|---|
| XP points | `base_xp = score * difficulty_multiplier` per item |
| Stars (1–3) | <60% = 1⭐, 60–80% = 2⭐, ≥80% = 3⭐ |
| Daily streak | Track `last_practice_date`; reset if gap > 24h |
| Level badges | Unlocked on level completion; shown on dashboard |
| Leaderboard | Top 10 by weekly XP (opt-in; privacy-safe for children) |
| Achievements | "First Word!", "7-Day Streak!", "Perfect Score!" |

---

## 11. Data Privacy (Children)

- Audio recordings stored locally by default; Azure audio is NOT retained (Azure deletes after processing)
- No PII sent to LLM; only the word + phoneme error type
- Parental consent flow in registration (Phase 2)
- COPPA-compliant: no ads, no tracking, no social sharing without parent action

---

## 12. Deployment Roadmap

| Phase | Scope | Timeline |
|---|---|---|
| **Phase 1** | Scaffold, DB schema, Streamlit UI stubs, data JSONs | ✅ Done |
| **Phase 2** | Whisper integration, Azure scoring, Level 1 fully playable | Week 1–2 |
| **Phase 3** | Level 2 (words), LLM feedback, login/auth wired to DB | Week 3–4 |
| **Phase 4** | Level 3 vocabulary, streak tracking, XP system | Week 5–6 |
| **Phase 5** | Levels 4–5 (sentences + stories), pause detection | Week 7–9 |
| **Phase 6** | React Native mobile app (iOS + Android) | Week 10–14 |
| **Phase 7** | Levels 6–8, grammar engine, free conversation with LLM | Week 15+ |

---

## 13. Local Development Setup

```bash
# 1. Install OS dependencies
brew install espeak-ng          # macOS
# sudo apt-get install espeak-ng  # Ubuntu

# 2. Clone and enter project
cd ~/IdeaProjects/english-tutor

# 3. Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 4. Install Python packages
pip install -r backend/requirements.txt

# 5. Copy secrets
cp .env.example .env
# edit .env — add AZURE_SPEECH_KEY and OPENAI_API_KEY

# 6. Initialise database
python scripts/setup_db.py

# 7. Start backend API
uvicorn backend.app.main:app --reload --port 8000
# → http://localhost:8000/health should return {"status":"ok"}

# 8. Start Streamlit frontend (new terminal)
cd frontend
streamlit run app.py
# → http://localhost:8501
```

---

## 14. Key Technical Risks & Mitigations

| Risk | Mitigation |
|---|---|
| Azure free tier (5 hrs/month) exhausted | SpeechBrain offline fallback; cache scores for identical (word, accent) pairs |
| Whisper too slow on CPU | Use `tiny` model in dev; `base` for prod; GPU if available |
| espeak-ng not installed | Setup script auto-checks and prints install instructions |
| phonemizer Hindi support incomplete | Pre-compute Hindi IPA hints offline; store in JSON (already done) |
| LLM cost at scale | Cache responses keyed by (target_word, weak_phoneme); most responses repeat |
| React Native audio quality on Android | Use 16kHz mono WAV; test on mid-range devices early |
| Children's accents vary widely | Collect anonymised audio samples with consent for fine-tuning (Phase 7+) |
