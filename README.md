# 🌟 English Tutor

> Pronunciation-first English learning app for Hindi speakers — powered by AI.

---

## Start From Scratch

### 🐳 Docker — One Command (Recommended)

```bash
cd ~/IdeaProjects/english-tutor

# 1. Fill in secrets (first time only)
cp .env.example .env
# Edit .env: set AZURE_SPEECH_KEY, AZURE_SPEECH_REGION, SECRET_KEY

# 2. Start everything
docker compose up -d

# 3. Verify
curl http://localhost:8000/health    # → {"status":"ok"}
open http://localhost:3000           # React UI
```

Stop: `docker compose down`  
Full reset (wipes data): `docker compose down -v`

---

### 💻 Local (No Docker) — 4 Terminals

**Terminal 1 — Ollama LLM**
```bash
ollama serve
```

**Terminal 2 — FastAPI Backend**
```bash
cd ~/IdeaProjects/english-tutor

python3.12 -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements.txt greenlet asyncpg

cp .env.example .env          # fill in AZURE_SPEECH_KEY + SECRET_KEY
python scripts/setup_db.py    # seed DB (first time only)

cd backend
uvicorn app.main:app --reload --port 8000
```

**Terminal 3 — React Frontend**
```bash
cd ~/IdeaProjects/english-tutor/english-tutor-react
npm install                   # first time only
npm run dev
```

**Terminal 4 — Streamlit (optional backup UI)**
```bash
cd ~/IdeaProjects/english-tutor
source .venv/bin/activate
cd frontend && streamlit run app.py
```

| Service | URL |
|---|---|
| React UI | http://localhost:3000 |
| API | http://localhost:8000 |
| API Docs | http://localhost:8000/docs |
| Streamlit | http://localhost:8501 |
| Ollama | http://localhost:11434 |

📖 Full commands + troubleshooting → [`docs/START_FROM_SCRATCH.md`](docs/START_FROM_SCRATCH.md)

---

### 🌐 Tailscale Hybrid (Mac backend + Azure React)

```bash
docker compose up -d backend postgres
sudo tailscale funnel 8000
# Get URL: tailscale funnel status
# Then build React with that URL + deploy to Azure Static Web Apps
```

📖 Full guide → [`docs/HYBRID_DEPLOYMENT_TAILSCALE.md`](docs/HYBRID_DEPLOYMENT_TAILSCALE.md)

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
