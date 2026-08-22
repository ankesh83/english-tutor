# Start From Scratch — All Servers

> Run this when you've freshly cloned the repo, switched machines, or want a clean slate.

---

## Option A — Docker (Recommended, One Command)

### Prerequisites (one-time)
```bash
brew install docker          # or download Docker Desktop
brew install tailscale       # only if using Tailscale hybrid setup
```

### Step 1 — Configure secrets
```bash
cd ~/IdeaProjects/english-tutor

cp .env.example .env
# Open .env and fill in:
#   AZURE_SPEECH_KEY=your_key_here
#   AZURE_SPEECH_REGION=eastus
#   SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))")
```

### Step 2 — Start everything
```bash
docker compose up -d
```

### Step 3 — Verify
```bash
docker compose ps                        # all services should be "healthy"
curl http://localhost:8000/health        # → {"status":"ok","version":"0.2.0"}
open http://localhost:3000               # React UI
```

### Step 4 (optional) — Start with local LLM (Ollama)
```bash
docker compose --profile local-llm up -d
docker exec et-ollama ollama pull llama3.1:8b   # one-time ~5GB download
```

### Stop / Reset
```bash
docker compose down          # stop (data preserved)
docker compose down -v       # stop + wipe all data (full reset)
```

---

## Option B — Local (No Docker)

Run **each block in a separate terminal tab**.

### Prerequisites (one-time)
```bash
# macOS
brew install python@3.12 espeak-ng ffmpeg node ollama

# Confirm Python version (MUST be 3.12, not 3.13+)
python3.12 --version
```

### Terminal 1 — Ollama LLM
```bash
ollama serve                          # starts on http://localhost:11434
# In a new shell (one-time model download ~5GB):
ollama pull llama3.1:8b
```

### Terminal 2 — FastAPI Backend
```bash
cd ~/IdeaProjects/english-tutor

# Create venv (first time only)
python3.12 -m venv .venv

# Activate
source .venv/bin/activate

# Install deps (first time only)
pip install -r backend/requirements.txt
pip install greenlet asyncpg

# Copy and fill secrets (first time only)
cp .env.example .env
# Edit .env: set AZURE_SPEECH_KEY, AZURE_SPEECH_REGION, SECRET_KEY

# Seed database (first time only, or after reset)
python scripts/setup_db.py

# Start backend
cd backend
uvicorn app.main:app --reload --port 8000
```

Backend runs at **http://localhost:8000**  
API docs at **http://localhost:8000/docs**

### Terminal 3 — React Frontend
```bash
cd ~/IdeaProjects/english-tutor/english-tutor-react

# Install packages (first time only)
npm install

# Start dev server
npm run dev
```

React UI runs at **http://localhost:3000**

### Terminal 4 — Streamlit (backup UI, optional)
```bash
cd ~/IdeaProjects/english-tutor

source .venv/bin/activate   # reuse the same venv

cd frontend
streamlit run app.py
```

Streamlit runs at **http://localhost:8501**

---

## Option C — Tailscale (Everything Local, UI Exposed to Internet)

Everything runs on your Mac. Only **port 3000 (UI)** is exposed publicly via Tailscale.  
nginx proxies API calls internally — backend stays completely private.

```
Internet users
      │
      ▼
Tailscale Funnel → localhost:3000 (nginx + React)
      │  nginx proxies /auth/* /users/* /pronunciation/* etc.
      ▼
localhost:8000 (FastAPI — private, never exposed)
      │
      ▼
localhost:5432 (PostgreSQL — private)
```

### Step 1 — Prevent Mac from sleeping
```bash
caffeinate -i &
```

### Step 2 — Start all services
```bash
cd ~/IdeaProjects/english-tutor
docker compose up -d
```

### Step 3 — Verify locally first
```bash
curl http://localhost:8000/health    # → {"status":"ok"}
open http://localhost:3000           # React UI — test everything works
```

### Step 4 — Enable Tailscale Funnel on port 3000 only
```bash
sudo tailscale funnel 3000
```

### Step 5 — Get your public URL
```bash
tailscale funnel status
# → https://ankesh-macbook.tail6bc4a.ts.net
```

### Step 6 — Update CORS in `.env` and restart
```env
ALLOWED_ORIGINS=http://localhost:3000,https://ankesh-macbook.tail6bc4a.ts.net
```
```bash
docker compose restart backend
```

### Step 7 — Test public URL
```bash
curl https://ankesh-macbook.tail6bc4a.ts.net/health
# → {"status":"ok","version":"0.2.0"}
# Then open that URL in a browser on any device
```

> ⚠️ **Mac must stay awake and online** for Tailscale to work.  
> `caffeinate -i &` keeps it awake while terminal is open.

### Stop Funnel
```bash
sudo tailscale funnel reset     # stop all funnels
# or
docker compose down             # stop all containers
```

---

## Quick Reference — All Service URLs

| Service         | URL                        | Started by          |
|-----------------|----------------------------|---------------------|
| FastAPI backend | http://localhost:8000       | Docker / uvicorn    |
| API docs        | http://localhost:8000/docs  | FastAPI auto        |
| React UI        | http://localhost:3000       | Docker / npm run dev|
| Streamlit UI    | http://localhost:8501       | streamlit run app.py|
| Ollama LLM      | http://localhost:11434      | Docker / ollama serve|
| PostgreSQL      | localhost:5432              | Docker              |

---

## Troubleshooting

### Backend won't start — "ModuleNotFoundError: No module named 'app'"
```bash
# Must run uvicorn from inside the backend/ directory
cd backend
uvicorn app.main:app --reload --port 8000
```

### "audioop" import error
```bash
# You're using Python 3.13+. Must use 3.12.
python3.12 -m venv .venv   # recreate venv with correct Python
```

### Port already in use
```bash
# Kill whatever is using port 8000
lsof -ti:8000 | xargs kill -9
# Or port 3000
lsof -ti:3000 | xargs kill -9
```

### Docker backend keeps restarting
```bash
docker compose logs backend --tail 50
# Common causes:
#   - AZURE_SPEECH_KEY missing in .env
#   - SECRET_KEY still set to default placeholder
#   - PostgreSQL not ready yet (wait 30s and check again)
```

### React shows blank page / can't reach backend
```bash
# Check VITE_BACKEND_URL is correct
grep VITE_BACKEND_URL english-tutor-react/.env 2>/dev/null || echo "Not set — using default http://localhost:8000"
```

### "No items found" in the app — DB not seeded
```bash
# Docker:
docker exec et-backend python /app/../scripts/setup_db.py

# Local:
cd ~/IdeaProjects/english-tutor
source .venv/bin/activate
python scripts/setup_db.py
```

---

## See Also

- [`docs/LOCAL_SETUP.md`](LOCAL_SETUP.md) — detailed step-by-step local setup
- [`docs/DOCKER_SETUP.md`](DOCKER_SETUP.md) — full Docker + Tailscale guide
- [`docs/HYBRID_DEPLOYMENT_TAILSCALE.md`](HYBRID_DEPLOYMENT_TAILSCALE.md) — Mac backend + Azure React
- [`docs/AZURE_FULL_DEPLOYMENT.md`](AZURE_FULL_DEPLOYMENT.md) — full cloud deployment
