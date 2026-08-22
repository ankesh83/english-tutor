# Local Development Setup Guide — English Tutor App

**Time required:** 30–60 minutes (first time)  
**Platform:** macOS (Apple Silicon M1/M2/M3 or Intel)  
**Skill level:** Developer with basic terminal knowledge

---

## What You'll Run Locally

| Service | Port | Description |
|---|---|---|
| FastAPI Backend | 8000 | Python API — pronunciation scoring, auth, curriculum |
| Streamlit UI (backup) | 8501 | Original Python frontend |
| React UI | 3000 | Modern React frontend |
| Ollama (optional) | 11434 | Local LLM for Tara's feedback |

Database: SQLite (file-based, no server needed for local dev)

---

## Prerequisites Checklist

Before starting, verify you have these installed:

```bash
# Check Python version (need 3.12)
python3.12 --version
# If missing: brew install python@3.12

# Check Node.js (need v18+)
node --version
# If missing: brew install node

# Check npm
npm --version

# Check Homebrew
brew --version
# If missing: /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Check git
git --version
```

---

## Step 1 — Clone the Repository

```bash
git clone https://github.com/ankesh83/english-tutor.git
cd english-tutor

# Verify structure
ls
# Should show: backend/ frontend/ english-tutor-react/ data/ docs/ scripts/
```

---

## Step 2 — Install System Dependencies

These are OS-level tools required by Python packages.

```bash
# Text-to-phoneme converter (required by the pronunciation guide)
brew install espeak-ng

# Audio format converter (required by Whisper and audio processing)
brew install ffmpeg

# Verify both installed
espeak-ng --version
ffmpeg -version | head -1
```

**Why needed:**
- `espeak-ng` → converts words to IPA phonemes (e.g. "apple" → /ˈæp.əl/)
- `ffmpeg` → converts browser WebM audio to WAV format for Azure Speech API

---

## Step 3 — Create Python Virtual Environment

**Important:** Use Python 3.12, not 3.13 or 3.14. Some audio packages (`audioop`) were removed in Python 3.13+.

```bash
# From the project root
cd ~/english-tutor   # or wherever you cloned it

# Create venv with Python 3.12 specifically
python3.12 -m venv .venv

# Activate venv
source .venv/bin/activate

# Verify you're using the venv Python
which python3
# Should show: .../english-tutor/.venv/bin/python3

python3 --version
# Should show: Python 3.12.x
```

---

## Step 4 — Install Python Dependencies

```bash
# Make sure venv is active (you should see (.venv) in your terminal prompt)
source .venv/bin/activate

# Install all backend + frontend dependencies
# ⚠️  This requires internet access (not on VPN)
# ⚠️  torch is ~2GB — takes 5-10 minutes on fast internet
pip install -r backend/requirements.txt

# Install the missing greenlet package (needed for async SQLAlchemy)
pip install greenlet

# Verify key packages installed
python3 -c "import fastapi, sqlalchemy, streamlit; print('Core packages OK')"
python3 -c "import azure.cognitiveservices.speech; print('Azure Speech SDK OK')"
```

**If pip install times out (VPN/corporate network):**  
Disconnect from VPN first, then run pip install.

---

## Step 5 — Configure Environment Variables

```bash
# Copy the example env file
cp .env.example .env

# Open .env in your editor
open -e .env   # or: nano .env / code .env
```

Edit these values in `.env`:

```env
# ── REQUIRED ──────────────────────────────────────────────────────────────────

# Azure Speech — get free key at portal.azure.com
# Free tier: 5 hours/month, never expires
# See docs/AZURE_SPEECH_SETUP.md for step-by-step instructions
AZURE_SPEECH_KEY=paste_your_key_1_here
AZURE_SPEECH_REGION=eastus

# Database — use absolute path to avoid "database is locked" issues
# Replace /Users/YOUR_USERNAME with your actual home path
DATABASE_URL=sqlite+aiosqlite:////Users/YOUR_USERNAME/english-tutor/english_tutor.db

# Auth — generate a random key (copy the output of the command below)
# python3 -c "import secrets; print(secrets.token_hex(32))"
SECRET_KEY=paste_generated_key_here

# ── OPTIONAL ───────────────────────────────────────────────────────────────────

# Ollama (free local LLM for Tara's feedback — skip if Ollama not installed)
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1:8b

# OpenAI (alternative to Ollama — skip if using Ollama)
OPENAI_API_KEY=your_openai_api_key_here

# App settings (leave as-is for local dev)
APP_ENV=development
WHISPER_MODEL=base
PASS_THRESHOLD=80
```

**Generate a SECRET_KEY:**
```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
# Copy the output and paste it as SECRET_KEY in .env
```

**Find your absolute path for DATABASE_URL:**
```bash
echo "sqlite+aiosqlite://$(pwd)/english_tutor.db"
# Copy this output and paste as DATABASE_URL in .env
```

---

## Step 6 — Initialise the Database

```bash
# Make sure venv is active
source .venv/bin/activate

# Create all tables and seed curriculum data
python scripts/setup_db.py
```

**Expected output:**
```
Database : sqlite:////Users/yourname/english-tutor/english_tutor.db
✅ Tables created.
  Level 1 — Alphabets: 26 items seeded
  Level 2 — Words: 26 items seeded
  Level 3 — Vocabulary: 62 items seeded
  Level 4 — Sentences: 60 items seeded
  Level 5 — Stories: 7 items seeded
  Level 6 — Grammar: 12 items seeded
  Level 7 — Paragraphs: 15 items seeded
  Level 8 — Conversations: 10 items seeded

✅ Database ready.
```

If you see `0 items seeded` for levels 1-2, they were already seeded (safe to ignore).

---

## Step 7 — Start the FastAPI Backend

Open a **new terminal tab** and run:

```bash
cd ~/english-tutor/backend
source ../.venv/bin/activate

uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Verify it's running:**
```bash
# In another terminal:
curl http://localhost:8000/health
# Expected: {"status":"ok","version":"0.2.0"}

# Check all routes loaded:
curl http://localhost:8000/openapi.json | python3 -c "import json,sys; print(list(json.load(sys.stdin)['paths'].keys()))"
```

Leave this terminal running throughout your session.

---

## Step 8A — Start the React Frontend (Recommended)

Open another **new terminal tab**:

```bash
cd ~/english-tutor/english-tutor-react

# First time only: install Node packages
# ⚠️  Requires internet — disconnect VPN first
npm install

# Start the React development server
npm run dev
```

Open your browser: **http://localhost:3000**

The React app proxies all API calls to `localhost:8000` automatically (configured in `vite.config.ts`).

---

## Step 8B — Start the Streamlit UI (Backup/Alternative)

If you prefer the original Streamlit interface:

```bash
cd ~/english-tutor/frontend
source ../.venv/bin/activate

streamlit run app.py --server.port 8501
```

Open: **http://localhost:8501**

---

## Step 9 — Optional: Start Ollama for LLM Feedback

Ollama generates Tara's friendly feedback after pronunciation scoring. Without it, a template fallback is used.

```bash
# Install Ollama if not already installed
brew install ollama
# OR download from https://ollama.com

# Pull the model (one-time, ~5GB download)
ollama pull llama3.1:8b

# Start Ollama server
ollama serve &

# Verify
curl http://localhost:11434/api/tags
```

---

## Summary: All Services Running

When everything is set up, you should have these running in separate terminals:

| Terminal | Command | URL |
|---|---|---|
| Terminal 1 | `uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload` | http://localhost:8000 |
| Terminal 2 | `npm run dev` (in english-tutor-react/) | http://localhost:3000 |
| Terminal 3 | `ollama serve` (optional) | http://localhost:11434 |

**Quick start script** (after first-time setup, save as `start.sh` in project root):

```bash
#!/bin/bash
# start.sh — start all services

# Activate venv
source .venv/bin/activate

# Start backend in background
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload > /tmp/backend.log 2>&1 &
BACKEND_PID=$!
echo "✅ Backend started (PID $BACKEND_PID) → http://localhost:8000"

# Start React frontend in background
cd ../english-tutor-react
npm run dev > /tmp/frontend.log 2>&1 &
FRONTEND_PID=$!
echo "✅ React frontend started (PID $FRONTEND_PID) → http://localhost:3000"

# Start Ollama if installed
if command -v ollama &> /dev/null; then
    ollama serve > /tmp/ollama.log 2>&1 &
    echo "✅ Ollama started → http://localhost:11434"
fi

echo ""
echo "Open http://localhost:3000 in your browser"
echo "Stop all: kill $BACKEND_PID $FRONTEND_PID"
```

```bash
chmod +x start.sh
./start.sh
```

---

## Troubleshooting

### ❌ `No module named 'app'` when starting uvicorn

**Cause:** Running uvicorn from the wrong directory.

```bash
# WRONG — from project root:
uvicorn backend.app.main:app   # ← fails

# CORRECT — must be from backend/ directory:
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

---

### ❌ `DATABASE_URL` shows empty or wrong path

**Cause:** The `.env` file has a relative path (`./english_tutor.db`) but uvicorn runs from `backend/`, creating the DB in the wrong place.

**Fix:** Use an absolute path in `.env`:
```bash
# Find your absolute path:
echo "sqlite+aiosqlite://$(pwd)/english_tutor.db"
# Copy and paste this into .env as DATABASE_URL
```

---

### ❌ `No items found. Run setup_db.py first.`

**Cause:** The DB file the backend is reading is empty (different from the one you seeded).

**Diagnose:**
```bash
python3 -c "
import sqlite3, os
from pathlib import Path
db = Path('english_tutor.db')
if db.exists():
    conn = sqlite3.connect(db)
    count = conn.execute('SELECT COUNT(*) FROM curriculum_items').fetchone()[0]
    print(f'DB at {db.absolute()} has {count} items')
else:
    print(f'No DB at {db.absolute()}')
"
```

**Fix:** Set absolute `DATABASE_URL` in `.env` (see above), then re-run `python scripts/setup_db.py`.

---

### ❌ Azure Speech returns `SPXERR_INVALID_HEADER` / `0xa`

**Cause:** The audio from the browser is in WebM format, not WAV. The backend now handles this automatically with ffmpeg.

**Fix:** Make sure `ffmpeg` is installed:
```bash
which ffmpeg
ffmpeg -version | head -1
# If missing: brew install ffmpeg
```

---

### ❌ `AZURE_SPEECH_KEY` not loading / scoring returns 503

**Cause 1:** The `.env` file key is wrong or not set.
```bash
cd backend
source ../.venv/bin/activate
python3 -c "from app.config import get_settings; s=get_settings(); print('key set:', bool(s.azure_speech_key), 'len:', len(s.azure_speech_key))"
```

**Cause 2:** The `.azure_quota.json` file is marked exhausted.
```bash
cat .azure_quota.json
# If "exhausted": true, reset it:
echo '{"month":"2026-08","seconds_used":0.0,"exhausted":false}' > .azure_quota.json
```

---

### ❌ `greenlet` / `no such column: age_min` error on startup

**Fix:** Install greenlet and add missing DB columns:
```bash
source .venv/bin/activate
pip install greenlet

python3 -c "
import sqlite3
conn = sqlite3.connect('english_tutor.db')
for col, default in [('age_min','6'),('age_max','16')]:
    try:
        conn.execute(f'ALTER TABLE curriculum_items ADD COLUMN {col} INTEGER DEFAULT {default}')
        print(f'Added {col}')
    except Exception as e:
        print(f'{col}: {e}')
try:
    conn.execute('ALTER TABLE users ADD COLUMN age INTEGER')
    print('Added users.age')
except Exception as e:
    print(f'users.age: {e}')
conn.commit()
conn.close()
"
```

---

### ❌ `npm install` times out / blocked

**Cause:** Corporate VPN blocks npm registry.

**Fix:** Disconnect VPN, then run `npm install`.

---

### ❌ `pip install` times out

**Cause:** Corporate VPN blocks PyPI.

**Fix:** Disconnect VPN, then run `pip install -r backend/requirements.txt`.

---

### ❌ `pydub` / `audioop` error (Python 3.13+)

**Cause:** `audioop` module was removed in Python 3.13. The app requires Python 3.12.

**Fix:** Recreate venv with Python 3.12:
```bash
deactivate
rm -rf .venv
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
pip install greenlet
```

---

### ❌ React app shows blank page or network error

**Check 1:** Is the backend running?
```bash
curl http://localhost:8000/health
```

**Check 2:** Is Vite proxying correctly?
```bash
curl http://localhost:3000/health
# Should also return {"status":"ok"}
```

**Check 3:** Restart both servers:
```bash
pkill -f uvicorn; pkill -f "vite"
# Then restart both (Steps 7 and 8A)
```

---

### ❌ Login shows "Expecting value: line 1 column 1"

**Cause:** Backend returned a non-JSON response (usually an error HTML page from a crash).

**Fix:** Check backend logs:
```bash
cat /tmp/backend.log | tail -30
# Or watch live: tail -f /tmp/backend.log
```

---

### ❌ Pronunciation scoring: "Could not reach the scoring server"

This means `/pronunciation/assess` returned a non-200 status. Check backend logs for the real error.

Common causes:
1. Azure key not set → 503 (set `AZURE_SPEECH_KEY` in `.env`)
2. ffmpeg missing → audio conversion fails (install with `brew install ffmpeg`)
3. Quota exhausted → `.azure_quota.json` exhausted flag (reset it as shown above)

---

### ❌ `SpeechBrain pretrained` deprecation warning

This is a warning only, not an error. The scorer still works. To fix properly:
```python
# In backend/app/services/assessment/__init__.py, change:
from speechbrain.pretrained import EncoderClassifier
# To:
from speechbrain.inference.speaker import EncoderClassifier
```

---

## Verifying the Full Stack Works

Run this checklist end-to-end:

```bash
# 1. Backend health
curl http://localhost:8000/health
# ✅ Expected: {"status":"ok","version":"0.2.0"}

# 2. Curriculum data loaded
curl http://localhost:8000/curriculum/level/1 | python3 -c "import json,sys; d=json.load(sys.stdin); print(f'{len(d)} items, first: {d[0][\"text\"]}')"
# ✅ Expected: 26 items, first: A

# 3. Register a test user
curl -s -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"testuser99","display_name":"Test","password":"test1234"}' | python3 -m json.tool
# ✅ Expected: JSON with access_token and user_id

# 4. Login
curl -s -X POST http://localhost:8000/auth/login \
  -d "username=testuser99&password=test1234" \
  -H "Content-Type: application/x-www-form-urlencoded" | python3 -m json.tool
# ✅ Expected: JSON with access_token

# 5. TTS audio
curl -s "http://localhost:8000/pronunciation/tts?text=apple&mode=slow" -o /tmp/test.wav
ls -lh /tmp/test.wav
# ✅ Expected: file size ~30-60KB (not 0 bytes)

# 6. React frontend
curl -s -o /dev/null -w "%{http_code}" http://localhost:3000
# ✅ Expected: 200
```

If all 6 pass, your setup is complete.

---

## File Structure Reference

```
english-tutor/
├── backend/                    ← FastAPI Python server
│   ├── app/
│   │   ├── main.py             ← app entry point, all routes registered
│   │   ├── config.py           ← reads .env, provides settings singleton
│   │   ├── api/                ← REST endpoints
│   │   │   ├── auth.py         ← /auth/login, /auth/register
│   │   │   ├── users.py        ← /users/{id}/progress, /stats, /sessions
│   │   │   ├── curriculum.py   ← /curriculum/level/{n}
│   │   │   ├── pronunciation.py← /pronunciation/assess, /pronunciation/tts
│   │   │   └── conversation.py ← /conversation/turn
│   │   ├── db/
│   │   │   ├── models.py       ← SQLAlchemy ORM models
│   │   │   └── session.py      ← async DB session factory
│   │   └── services/
│   │       ├── assessment/     ← Azure + SpeechBrain scoring
│   │       ├── llm/            ← Ollama/OpenAI feedback
│   │       ├── curriculum/     ← XP, level unlock logic
│   │       └── grammar/        ← Grammar game checker
│   └── requirements.txt
│
├── english-tutor-react/        ← React + TypeScript frontend
│   ├── src/
│   │   ├── App.tsx             ← routing (Login → Dashboard → Practice)
│   │   ├── api/client.ts       ← all backend API calls
│   │   ├── context/            ← AuthContext (user, token)
│   │   ├── hooks/              ← useAudio (microphone recording)
│   │   ├── components/         ← HearButton, MicButton, ScoreCard, etc.
│   │   ├── screens/            ← LoginScreen, DashboardScreen
│   │   └── screens/practice/   ← Level1Alphabets ... Level8Conversation
│   ├── vite.config.ts          ← dev proxy: /auth → localhost:8000
│   └── package.json
│
├── frontend/                   ← Streamlit (backup UI)
│   ├── app.py                  ← main entry point
│   └── pages/                  ← _01_login, _02_dashboard, _03_practice
│
├── data/                       ← JSON curriculum data files
│   ├── alphabets.json          ← Level 1
│   ├── level2_words.json       ← Level 2
│   ├── level3_vocab.json       ← Level 3 (7 tiers, 62 words)
│   ├── sentences.json          ← Level 4
│   ├── stories.json            ← Level 5
│   ├── grammar_rules.json      ← Level 6
│   ├── paragraph_prompts.json  ← Level 7
│   ├── conversation_scenarios.json ← Level 8
│   ├── vocabulary.json         ← Master vocabulary (native-speaker schema)
│   └── punctuation_lessons.json← Reading rules lesson data
│
├── scripts/
│   └── setup_db.py             ← create tables + seed all levels
│
├── .env                        ← your secrets (NOT committed to git)
├── .env.example                ← template showing all env vars
├── english_tutor.db            ← SQLite database (auto-created)
└── docs/                       ← all documentation
```

---

## Environment Variables Quick Reference

| Variable | Required | Description |
|---|---|---|
| `AZURE_SPEECH_KEY` | **Yes** | Azure Speech API key (free tier = 5 hrs/month) |
| `AZURE_SPEECH_REGION` | **Yes** | e.g. `eastus` |
| `DATABASE_URL` | **Yes** | Absolute path: `sqlite+aiosqlite:////full/path/to/english_tutor.db` |
| `SECRET_KEY` | **Yes** | Random 32-char string for JWT signing |
| `OLLAMA_BASE_URL` | No | `http://localhost:11434` if Ollama is running |
| `OLLAMA_MODEL` | No | `llama3.1:8b` |
| `OPENAI_API_KEY` | No | Alternative to Ollama for LLM feedback |
| `APP_ENV` | No | `development` (default) |
| `WHISPER_MODEL` | No | `base` (default). `tiny` = faster, `small` = more accurate |
| `PASS_THRESHOLD` | No | `80` (% score to unlock next level) |
