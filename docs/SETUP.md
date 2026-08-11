# English Tutor App — Complete Installation & Run Guide

> **Platform:** macOS (Apple Silicon or Intel)
> **Stack:** Python 3.11+, FastAPI, Streamlit, Whisper, Azure Speech, SpeechBrain, Ollama (Llama 3.1)

---

## Prerequisites

Ensure you have:

- macOS with [Homebrew](https://brew.sh)
- Python 3.11+ — `python3 --version`
- Ollama already running with Llama 3.1 8B

---

## Step 1 — OS-Level Dependencies

```bash
# Text-to-phoneme converter (required by phonemizer)
brew install espeak-ng

# Audio format converter (required by pydub for TTS reference audio)
brew install ffmpeg
```

Verify:

```bash
espeak-ng --version
ffmpeg -version
```

---

## Step 2 — Python Virtual Environment

```bash
cd ~/IdeaProjects/english-tutor

python3 -m venv .venv
source .venv/bin/activate

# Confirm Python is from venv
which python3
# Expected: .../english-tutor/.venv/bin/python3
```

---

## Step 3 — Install Python Dependencies

```bash
# Production deps (backend + frontend)
pip install -r backend/requirements.txt

# Dev deps — optional (testing, linting)
pip install -r backend/requirements-dev.txt
```

> **Note:** `torch` (~2 GB) and `openai-whisper` are large. Run on fast internet, not under proxy.

---

## Step 4 — Pull Ollama Model

Ollama must be running (`ollama serve` or Ollama desktop app).

```bash
# Pull Llama 3.1 8B if not already pulled
ollama pull llama3.1:8b

# Confirm it is available
ollama list
```

---

## Step 5 — Pre-download Whisper Model

```bash
source .venv/bin/activate

# Downloads base model (~150 MB) to ~/.cache/whisper/
python3 -c "import whisper; whisper.load_model('base'); print('Whisper base model ready')"
```

Available sizes (set `WHISPER_MODEL` in `.env`):

| Model  | Size    | Speed   | Accuracy |
|--------|---------|---------|----------|
| tiny   | ~75 MB  | Fastest | Lower    |
| base   | ~150 MB | Fast    | Good     |
| small  | ~460 MB | Medium  | Better   |
| medium | ~1.5 GB | Slow    | Best     |

---

## Step 6 — Configure Environment

```bash
cp .env.example .env
open -e .env   # or: nano .env / code .env
```

Key values to set:

```env
# Azure Speech — get free key at portal.azure.com (5 hrs/month free)
# Leave blank to use SpeechBrain offline scorer instead
AZURE_SPEECH_KEY=your_azure_speech_key_here
AZURE_SPEECH_REGION=eastus

# Ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1:8b

# Whisper model size
WHISPER_MODEL=base

# Leave as-is for local dev
DATABASE_URL=sqlite+aiosqlite:///./english_tutor.db
APP_ENV=development
PASS_THRESHOLD=80
```

> Azure is **optional** — if `AZURE_SPEECH_KEY` is blank the app automatically
> uses SpeechBrain (offline, free, no per-phoneme detail).

---

## Step 7 — Initialise the Database

```bash
source .venv/bin/activate
python scripts/setup_db.py
```

Expected output:
```
Creating tables...
Seeding curriculum items from data/alphabets.json ...
Seeding curriculum items from data/level2_words.json ...
Seeding curriculum items from data/level3_vocab.json ...
Database ready: english_tutor.db
```

---

## Step 8 — Start the Application

Open **two terminal tabs**. Both need the venv active.

### Terminal 1 — Backend API

```bash
cd ~/IdeaProjects/english-tutor
source .venv/bin/activate

uvicorn backend.app.main:app --reload --port 8000
```

Verify:

```bash
curl http://localhost:8000/health
# Expected: {"status":"ok","version":"0.1.0"}
```

### Terminal 2 — Frontend (Streamlit)

```bash
cd ~/IdeaProjects/english-tutor/frontend
source ../.venv/bin/activate

streamlit run app.py
```

Opens automatically at: **http://localhost:8501**

---

## Full Cheatsheet — Copy-Paste All at Once

### One-Time Setup

```bash
brew install espeak-ng ffmpeg
cd ~/IdeaProjects/english-tutor
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
ollama pull llama3.1:8b
python3 -c "import whisper; whisper.load_model('base')"
cp .env.example .env
# Edit .env — set AZURE_SPEECH_KEY and OLLAMA_MODEL=llama3.1:8b
python scripts/setup_db.py
```

### Every Time You Work

```bash
# Terminal 1 — Backend
cd ~/IdeaProjects/english-tutor
source .venv/bin/activate
uvicorn backend.app.main:app --reload --port 8000

# Terminal 2 — Frontend
cd ~/IdeaProjects/english-tutor/frontend
source ../.venv/bin/activate
streamlit run app.py
```

---

## Optional — Docker Compose (Full Stack)

Requires Docker Desktop running.

```bash
# Start backend + frontend + PostgreSQL
docker compose up

# Include Ollama container
docker compose --profile local-llm up

# Stop everything
docker compose down
```

---

## App URLs

| Service            | URL                          |
|--------------------|------------------------------|
| Frontend           | http://localhost:8501        |
| Backend API        | http://localhost:8000        |
| Swagger UI         | http://localhost:8000/docs   |
| ReDoc              | http://localhost:8000/redoc  |

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `phonemizer` crashes: `espeak-ng not found` | `brew install espeak-ng` |
| `pydub` cannot convert audio | `brew install ffmpeg` |
| Whisper is very slow | Set `WHISPER_MODEL=tiny` in `.env` |
| Azure errors / no key | App auto-falls back to SpeechBrain |
| `ModuleNotFoundError` | `pip install -r backend/requirements.txt` |
| Port 8000 already in use | `lsof -i :8000` then kill the PID |
| Ollama model not found | `ollama pull llama3.1:8b` |
