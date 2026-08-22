# Fixes Log — English Tutor

> Running record of every bug, root cause, and fix applied to this project.  
> Add new entries at the top (newest first).

---

## [2026-08-22] setup_db.py — `ModuleNotFoundError: No module named 'app'` in Docker

**Error:**
```
ModuleNotFoundError: No module named 'app'
```

**Root cause 1 — wrong sys.path:**  
`setup_db.py` added `../backend` to sys.path. Locally this resolves to `backend/` (correct). In Docker, WORKDIR is `/app` (the backend root), so scripts are at `/app/scripts/` and `../backend` resolves to `/app/backend` which doesn't exist.

**Root cause 2 — async DB driver used with sync SQLAlchemy:**  
`DATABASE_URL` in Docker is `postgresql+asyncpg://...`. `setup_db.py` uses sync `create_engine` which doesn't accept asyncpg driver.

**Fix:**
```python
# Insert both paths — works in local and Docker
sys.path.insert(0, os.path.join(_script_dir, "..", "backend"))  # local
sys.path.insert(0, os.path.join(_script_dir, ".."))             # Docker

# Strip async drivers for sync SQLAlchemy
DATABASE_URL = (
    os.getenv("DATABASE_URL", ...)
    .replace("sqlite+aiosqlite", "sqlite")
    .replace("postgresql+asyncpg", "postgresql")
)
```

**Files changed:**  
- `scripts/setup_db.py`

---

## [2026-08-22] Tailscale — expose only port 3000, backend stays private

**Problem:**  
Exposing both port 3000 (UI) and port 8000 (backend) via Tailscale is complex. React builds `VITE_BACKEND_URL` at compile time — if set to `localhost:8000`, external users' browsers call *their own* localhost, not the Mac.

**Fix:**  
- `nginx.conf` updated to proxy all API paths (`/auth/*`, `/users/*`, `/curriculum/*`, `/pronunciation/*`, `/conversation/*`, `/health`) to `et-backend:8000` internally
- React built with `VITE_BACKEND_URL=""` (empty = relative URLs like `/auth/login`)
- Only port 3000 (nginx) needs Tailscale Funnel — backend is never publicly exposed
- No CORS issues — same origin (browser calls `https://your-mac.ts.net/auth/login`, nginx proxies internally)

**Command:**
```bash
sudo tailscale funnel 3000   # only this — backend stays private
```

**Files changed:**  
- `english-tutor-react/nginx.conf`
- `docker-compose.yml`
- `.env.example`
- `docs/START_FROM_SCRATCH.md`

---

## [2026-08-22] Docker build — `COPY ../scripts` fails

**Error:**
```
COPY ../scripts/docker-init.sh /docker-init.sh
failed to compute cache key: "/scripts/docker-init.sh": not found
```

**Root cause:**  
Docker build context for the backend was `./backend/`. Docker cannot access paths outside the build context (`../scripts/` is outside `./backend/`).

**Fix:**  
- Removed `COPY ../scripts/docker-init.sh` from `backend/Dockerfile`
- Inlined the script using `RUN cat > /docker-init.sh << 'INITEOF' ... INITEOF`
- Fixed volume mount in `docker-compose.yml`: `./scripts:/app/../scripts:ro` → `./scripts:/app/scripts:ro`

**Files changed:**  
- `backend/Dockerfile`
- `docker-compose.yml`

---

## [2026-08-22] docker-compose.yml — obsolete `version` field warning

**Error:**
```
WARN: the attribute `version` is obsolete, it will be ignored
```

**Root cause:**  
Docker Compose v2 no longer uses the `version:` key at the top of `docker-compose.yml`.

**Fix:**  
Removed `version: "3.9"` from `docker-compose.yml`.

**Files changed:**  
- `docker-compose.yml`

---

## [Earlier] Docker daemon not running

**Error:**
```
Cannot connect to the Docker daemon at unix:///var/run/docker.sock
```

**Root cause:**  
Docker Desktop / Rancher Desktop was not started.

**Fix:**  
Start Rancher Desktop (or Docker Desktop). Wait for tray icon to stop spinning, then verify with `docker info`.  
Note: Rancher Desktop must be set to **dockerd (moby)** container engine, not containerd/nerdctl.

---

## [Earlier] Port conflicts before Docker start

**Ports already in use at startup:**
- `11434` — local Ollama process already running
- `8501` — local Streamlit already running

**Fix:**  
- Port 8501 is fine — Docker does not use it.
- Port 11434 only conflicts if `--profile local-llm` is used. Kill local Ollama first: `pkill ollama`

---

## [Earlier] FastAPI — `ModuleNotFoundError: No module named 'app'`

**Error:**
```
ModuleNotFoundError: No module named 'app'
```

**Root cause:**  
`uvicorn app.main:app` was run from the project root instead of the `backend/` directory.

**Fix:**
```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

---

## [Earlier] `.env` file not found by backend config

**Root cause:**  
`config.py` used a relative path to find `.env`, which broke depending on the working directory.

**Fix:**  
Used `Path(__file__).resolve().parent.parent.parent` to build an absolute path to `.env` from the config file's own location.

**Files changed:**  
- `backend/app/core/config.py`

---

## [Earlier] `.azure_quota.json` written to wrong path

**Root cause:**  
Quota file path was relative; when uvicorn ran from `backend/`, the file was created inside `backend/` instead of the project root.

**Fix:**  
Used `_PROJECT_ROOT` (absolute) from config to anchor the quota file path.

**Files changed:**  
- `backend/app/services/assessment/__init__.py`

---

## [Earlier] Azure Speech returns `NoMatch` — incorrectly treated as quota exhausted

**Root cause:**  
Any `NoMatch` result (including no-speech / silence) was being treated as a quota/auth error, locking out Azure scoring for the rest of the month.

**Fix:**  
Introduced `_AZURE_QUOTA_ERROR` sentinel string. Only auth/key errors set the quota-exhausted flag. `NoMatch` for silence falls through to SpeechBrain fallback scorer without tripping the quota lock.

**Files changed:**  
- `backend/app/services/assessment/__init__.py`

---

## [Earlier] Browser WebM audio rejected by Azure Speech SDK

**Root cause:**  
React `MediaRecorder` produces WebM/Opus audio. Azure Speech SDK only accepts PCM WAV (16kHz, 16-bit, mono).

**Fix:**  
Backend `/pronunciation/assess` endpoint auto-converts any uploaded audio format to 16kHz WAV using an `ffmpeg` subprocess before passing to Azure.

**Files changed:**  
- `backend/app/api/pronunciation.py`

---

## [Earlier] `bcrypt`/`passlib` incompatibility

**Error:**
```
AttributeError: module 'bcrypt' has no attribute '__about__'
```

**Root cause:**  
`passlib` inspects `bcrypt.__about__` which was removed in newer bcrypt versions.

**Fix:**  
Replaced all `passlib` usage with direct `bcrypt` module calls (`bcrypt.hashpw`, `bcrypt.checkpw`).

**Files changed:**  
- `backend/app/core/security.py`

---

## [Earlier] `greenlet` missing — async SQLAlchemy fails

**Error:**
```
ImportError: greenlet is required for SQLAlchemy async
```

**Fix:**
```bash
pip install greenlet
```
Also added to `backend/Dockerfile`:
```dockerfile
RUN pip install --no-cache-dir asyncpg greenlet
```

---

## [Earlier] Python 3.13+ breaks `pydub` / `audioop`

**Error:**
```
ModuleNotFoundError: No module named 'audioop'
```

**Root cause:**  
`audioop` was removed from Python 3.13. `pydub` depends on it.

**Fix:**  
Must use **Python 3.12** for this project. Dockerfile uses `FROM python:3.12-slim`.

---

## [Earlier] SpeechBrain deprecated import path

**Error:**
```
ImportError: cannot import name 'EncoderClassifier' from 'speechbrain.pretrained'
```

**Fix:**
```python
# Old
from speechbrain.pretrained import EncoderClassifier
# Fixed
from speechbrain.inference.speaker import EncoderClassifier
```

---

## [Earlier] JWT login sending JSON instead of form data

**Root cause:**  
FastAPI's `/auth/login` uses OAuth2 `application/x-www-form-urlencoded`. The React client was sending JSON.

**Fix:**  
Changed `api_client.login()` to use `URLSearchParams` with `Content-Type: application/x-www-form-urlencoded`.

**Files changed:**  
- `english-tutor-react/src/api/client.ts`

---

## [Earlier] Streamlit strips `<script>` tags from `st.markdown()`

**Root cause:**  
Streamlit's markdown renderer sanitizes HTML and removes `<script>` tags, so JS-based TTS playback didn't work.

**Fix:**  
Switched "Hear it" button to fetch WAV audio from backend `/pronunciation/tts` endpoint and play via `st.audio(autoplay=True)`.

---

## [Earlier] Age columns missing in SQLite DB

**Error:**
```
OperationalError: table curriculum_items has no column named age_min
```

**Fix:**  
Applied ALTER TABLE commands to add missing columns:
```sql
ALTER TABLE curriculum_items ADD COLUMN age_min INTEGER;
ALTER TABLE curriculum_items ADD COLUMN age_max INTEGER;
ALTER TABLE users ADD COLUMN age INTEGER;
```

---

## [Earlier] CORS — hardcoded `allow_origins=["*"]` broke Tailscale/Azure setup

**Root cause:**  
Wildcard CORS with `allow_credentials=True` is rejected by browsers.

**Fix:**  
Read origins from `ALLOWED_ORIGINS` env var (comma-separated list).

```python
_raw_origins = os.getenv("ALLOWED_ORIGINS", "*")
_origins = [o.strip() for o in _raw_origins.split(",") if o.strip()]
```

**Files changed:**  
- `backend/app/main.py`
- `.env.example`

---

## [Earlier] `VITE_BACKEND_URL` must be baked at build time

**Root cause:**  
Vite replaces `import.meta.env.VITE_*` at build time, not runtime. Changing `.env` after building has no effect.

**Fix:**  
Must pass the URL as a build arg:
```bash
VITE_BACKEND_URL=https://your-url.ts.net npm run build
# or via Docker:
docker compose build --build-arg VITE_BACKEND_URL=https://your-url.ts.net frontend
```
