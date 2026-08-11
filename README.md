# 🌟 English Tutor

> Pronunciation-first English learning app for Hindi speakers — powered by AI.

---

## Quick Start (5 minutes)

```bash
# 1. Install espeak-ng (required for phoneme analysis)
brew install espeak-ng          # macOS
# sudo apt-get install espeak-ng  # Ubuntu/Debian

# 2. Create virtual environment
python3 -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r backend/requirements.txt

# 4. Set up secrets
cp .env.example .env
# Open .env and add your Azure Speech Key + OpenAI Key

# 5. Create database
python scripts/setup_db.py

# 6. Start API (Terminal 1)
uvicorn backend.app.main:app --reload --port 8000

# 7. Start UI (Terminal 2)
cd frontend && streamlit run app.py
```

Open **http://localhost:8501** in your browser.

---

## Getting API Keys

### Azure Speech (Pronunciation Assessment) — FREE 5 hrs/month
1. Go to [portal.azure.com](https://portal.azure.com)
2. Create → Cognitive Services → **Speech**
3. Choose **F0 (Free)** tier
4. Copy `Key 1` and your Region → paste into `.env`

### OpenAI (optional — for LLM feedback)
1. Go to [platform.openai.com](https://platform.openai.com)
2. API Keys → Create new key
3. Paste into `.env` as `OPENAI_API_KEY`
4. Or use **Ollama** (free, local): `brew install ollama && ollama pull llama3`

---

## Project Structure

```
english-tutor/
├── backend/
│   ├── app/
│   │   ├── main.py              ← FastAPI entry point
│   │   ├── db/models.py         ← Database schema
│   │   └── services/            ← Speech, phoneme, assessment, LLM
│   └── requirements.txt
├── frontend/
│   ├── app.py                   ← Streamlit main
│   └── pages/                   ← Login, Dashboard, Practice
├── data/
│   ├── alphabets.json           ← A-Z with IPA + Hindi hints
│   ├── level2_words.json        ← A for Apple vocabulary
│   └── level3_vocab.json        ← Core vocabulary ladder
├── scripts/
│   └── setup_db.py              ← Database initialiser
└── docs/
    └── DESIGN.md                ← Full technical design document
```

---

## Learning Levels

| Level | Topic | Status |
|---|---|---|
| 1 | Alphabet Pronunciation (A–Z) | 🚧 Phase 2 |
| 2 | A for Apple Words | 🚧 Phase 2 |
| 3 | Core Vocabulary Ladder | 📋 Planned |
| 4 | Simple Sentences | 📋 Planned |
| 5 | Short Stories | 📋 Planned |
| 6 | Practical Grammar | 📋 Planned |
| 7 | Sentence Construction | 📋 Planned |
| 8 | Advanced (Books/Essays) | 📋 Planned |

---

## Tech Stack

- **Backend:** FastAPI + SQLAlchemy + SQLite/PostgreSQL
- **Speech-to-Text:** OpenAI Whisper (free, local)
- **Phoneme Analysis:** phonemizer + espeak-ng (free)
- **Pronunciation Scoring:** Azure Speech SDK (free 5 hrs/month) + SpeechBrain fallback
- **LLM Feedback:** OpenAI GPT-4o-mini or Ollama (local, free)
- **Frontend:** Streamlit (Phase 1) → React Native (Phase 3)

---

## See Also

📖 [Full Technical Design Document](docs/DESIGN.md) — architecture, API contracts, phoneme pipeline, DB schema, deployment roadmap.
