# Docker Setup Guide — English Tutor App

**What this covers:** Running the entire app in Docker containers, portably on any machine or cloud provider.  
**Tailscale integration:** Exposing the local backend to the internet for free via Tailscale Funnel.

---

## Files Created

| File | Purpose |
|---|---|
| `backend/Dockerfile` | Backend image: Python 3.12 + espeak-ng + ffmpeg + all pip packages |
| `backend/.dockerignore` | Excludes .venv, .env, *.db from build context |
| `scripts/docker-init.sh` | Container entrypoint: waits for DB → seeds data → starts uvicorn |
| `english-tutor-react/Dockerfile` | React image: Node build → nginx static server (2-stage) |
| `english-tutor-react/nginx.conf` | SPA routing + static asset caching headers |
| `english-tutor-react/.dockerignore` | Excludes node_modules, dist from build context |
| `docker-compose.yml` | Orchestrates all services: backend + postgres + frontend + ollama |

---

## Architecture Inside Docker

```
docker network: et-net
       │
       ├── et-postgres  (port 5432)
       │       PostgreSQL 16 — persisted in named volume
       │
       ├── et-backend   (port 8000 → host 8000)
       │       FastAPI + uvicorn
       │       Reads data/*.json from bind mount
       │       Writes quota state to named volume
       │       Talks to postgres + ollama by container name
       │
       ├── et-frontend  (port 80 → host 3000)
       │       React SPA served by nginx
       │       VITE_BACKEND_URL baked in at build time
       │
       └── et-ollama    (port 11434) — optional, profile: local-llm
               Ollama LLM for Tara's feedback
```

When Tailscale Funnel is active:
```
Internet → Tailscale Funnel → host:8000 → et-backend container
```

---

## Prerequisites

```bash
# Docker Desktop must be running
docker --version        # v24+
docker compose version  # v2.20+
```

---

## Quick Start (Full Local Stack)

### Step 1 — Clone and configure

```bash
git clone https://github.com/ankesh83/english-tutor.git
cd english-tutor

cp .env.example .env
```

Edit `.env` — minimum required:

```env
# Get free key at portal.azure.com → Cognitive Services → Speech → F0 tier
AZURE_SPEECH_KEY=your_key_here
AZURE_SPEECH_REGION=eastus

# Generate: python3 -c "import secrets; print(secrets.token_hex(32))"
SECRET_KEY=your_random_32_char_string

# Restrict to your frontend URL (or keep * for local dev)
ALLOWED_ORIGINS=http://localhost:3000
```

> **Note:** `DATABASE_URL` and `OLLAMA_BASE_URL` are automatically overridden by `docker-compose.yml` to use container hostnames. You do not need to set them for Docker.

### Step 2 — Start all services

```bash
docker compose up -d
```

This starts:
- PostgreSQL (waits until healthy)
- Backend (waits for PostgreSQL, seeds data, starts uvicorn)
- React frontend (waits for backend health check, serves on port 3000)

### Step 3 — Verify

```bash
# Backend health
curl http://localhost:8000/health
# Expected: {"status":"ok","version":"0.2.0"}

# Curriculum data seeded
curl http://localhost:8000/curriculum/level/1 | python3 -m json.tool | head -10
# Expected: JSON array of 26 alphabet items

# Frontend
open http://localhost:3000
```

### Step 4 — View logs

```bash
docker compose logs -f backend     # backend logs
docker compose logs -f postgres    # DB logs
docker compose logs -f frontend    # nginx access logs
```

---

## Start with Ollama (Local LLM for Tara's Feedback)

```bash
# Start all services including Ollama
docker compose --profile local-llm up -d

# First time: pull the model (one-time, ~5GB download)
docker exec et-ollama ollama pull llama3.1:8b

# Verify Ollama is working
curl http://localhost:11434/api/tags
```

Update `.env` to use the Ollama container:
```env
OLLAMA_BASE_URL=http://ollama:11434
OLLAMA_MODEL=llama3.1:8b
```

Then restart the backend: `docker compose restart backend`

---

## Tailscale Funnel — Expose Backend to the Internet

Tailscale Funnel gives your Mac/machine a permanent public HTTPS URL without buying a domain or deploying to the cloud.

### Step 1 — Install and connect Tailscale

```bash
brew install tailscale
sudo tailscale up
# Opens browser — log in with your Tailscale account (free plan works)
```

### Step 2 — Enable Funnel for port 8000

```bash
sudo tailscale funnel 8000

# Verify it's active
tailscale funnel status
# Output: https://your-machine.tail1234.ts.net → http://127.0.0.1:8000
```

> **How it works:** Docker maps backend container port 8000 to host port 8000. Tailscale Funnel connects to host port 8000. No changes needed to Docker config.

### Step 3 — Get your Tailscale URL

```bash
tailscale funnel status | grep https
# Example: https://ankesh-macbook.tail6bc4a.ts.net
```

Save this — it's your permanent backend URL.

### Step 4 — Update CORS in .env

```env
# Allow your React frontend to call the backend
ALLOWED_ORIGINS=https://your-app.azurestaticapps.net,http://localhost:3000
```

Restart backend: `docker compose restart backend`

### Step 5 — Test via Tailscale URL

```bash
curl https://ankesh-macbook.tail6bc4a.ts.net/health
# Expected: {"status":"ok","version":"0.2.0"}
```

---

## Deploying the React Frontend to Azure (Free Tier)

When you want the React app publicly accessible (not just on localhost):

### Step 1 — Build React with Tailscale URL baked in

```bash
cd english-tutor-react

# Pass the Tailscale backend URL at build time
docker build \
  --build-arg VITE_BACKEND_URL=https://ankesh-macbook.tail6bc4a.ts.net \
  -t english-tutor-react:prod \
  .

# Extract the built files from the container
docker create --name et-extract english-tutor-react:prod
docker cp et-extract:/usr/share/nginx/html ./dist-prod
docker rm et-extract
```

OR build directly with npm (faster for deployment):

```bash
cd english-tutor-react
VITE_BACKEND_URL=https://ankesh-macbook.tail6bc4a.ts.net npm run build
# Output: dist/
```

### Step 2 — Deploy to Azure Static Web Apps (free)

```bash
# Install Azure Static Web Apps CLI (one-time)
npm install -g @azure/static-web-apps-cli

# Create Static Web App in Azure Portal (free tier)
# Then get deployment token:
az login
DEPLOY_TOKEN=$(az staticwebapp secrets list \
  --name your-app-name \
  --resource-group your-rg \
  --query "properties.apiKey" --output tsv)

# Deploy
swa deploy dist/ --deployment-token $DEPLOY_TOKEN --env production
```

### Step 3 — Add Azure URL to CORS

```env
ALLOWED_ORIGINS=https://gentle-ocean-abc123.azurestaticapps.net,http://localhost:3000
```

```bash
docker compose restart backend
```

---

## Rebuilding After Code Changes

### Backend code changed

```bash
docker compose build backend
docker compose up -d backend
```

### React code changed

```bash
# Rebuild with the correct backend URL
docker compose build \
  --build-arg VITE_BACKEND_URL=https://ankesh-macbook.tail6bc4a.ts.net \
  frontend

docker compose up -d frontend
```

Or for Azure deployment: rebuild `dist/` and run `swa deploy`.

### Data files changed (data/*.json)

No rebuild needed — the `data/` folder is bind-mounted read-only. Changes are reflected immediately. To re-seed the DB:

```bash
docker exec et-backend python /app/../scripts/setup_db.py
```

---

## Moving to a Different Machine

The entire setup is portable. On any machine with Docker:

```bash
git clone https://github.com/ankesh83/english-tutor.git
cd english-tutor
cp .env.example .env
# Edit .env with your Azure Speech key and Secret key

docker compose up -d
```

That's it — PostgreSQL is fully containerised, all data seeding is automatic.

---

## Moving to Cloud (Azure Container Apps)

When you're ready to run 24/7 without your Mac:

```bash
# 1. Tag and push images to Azure Container Registry
az acr login --name yourregistry
docker tag et-backend yourregistry.azurecr.io/english-tutor-backend:latest
docker push yourregistry.azurecr.io/english-tutor-backend:latest

# 2. Deploy backend to Azure Container Apps
az containerapp create \
  --name english-tutor-api \
  --resource-group english-tutor-rg \
  --environment english-tutor-env \
  --image yourregistry.azurecr.io/english-tutor-backend:latest \
  --target-port 8000 \
  --ingress external

# 3. Update VITE_BACKEND_URL to the Azure URL and rebuild/redeploy React
```

See `docs/AZURE_FULL_DEPLOYMENT.md` for the complete Azure guide.

---

## Docker Compose Commands Reference

```bash
# Start all services (background)
docker compose up -d

# Start with Ollama local LLM
docker compose --profile local-llm up -d

# Stop all services
docker compose down

# Stop and delete all data (full reset)
docker compose down -v

# View logs (follow)
docker compose logs -f

# View logs for one service
docker compose logs -f backend

# Restart one service
docker compose restart backend

# Rebuild one service image
docker compose build backend

# Open shell inside backend container
docker exec -it et-backend bash

# Run DB seed manually
docker exec et-backend python /app/../scripts/setup_db.py

# Check service health
docker compose ps
```

---

## Volumes Reference

| Volume | Contents | Backed up? |
|---|---|---|
| `postgres_data` | All user accounts, progress, practice results | Recommended |
| `audio_data` | User pronunciation recordings | Optional |
| `ollama_models` | Downloaded LLM model weights (~5GB) | Optional (can re-pull) |
| `quota_state` | Azure Speech monthly quota tracker | Optional |

### Backup PostgreSQL data

```bash
# Export
docker exec et-postgres pg_dump -U et_user english_tutor > backup.sql

# Restore
cat backup.sql | docker exec -i et-postgres psql -U et_user -d english_tutor
```

---

## Troubleshooting

### Backend container keeps restarting

```bash
docker compose logs backend --tail 50
```

Common causes:
- PostgreSQL not ready yet (should self-resolve in 30-60s)
- `AZURE_SPEECH_KEY` missing in `.env`
- `SECRET_KEY` still set to the default value

### "No items found" in the React app

The DB didn't get seeded. Re-run manually:

```bash
docker exec et-backend python /app/../scripts/setup_db.py
```

### Port 8000 already in use on host

Either stop the non-Docker uvicorn (`pkill -f uvicorn`) or change the host port in `docker-compose.yml`:

```yaml
ports:
  - "8001:8000"   # use localhost:8001 instead
```

### Tailscale Funnel shows "no funnel active"

```bash
sudo tailscale funnel 8000   # re-run after Tailscale updates
tailscale funnel status
```

### React shows blank page after rebuild

The `VITE_BACKEND_URL` is wrong or missing. Check:
```bash
docker exec et-frontend cat /usr/share/nginx/html/assets/*.js | grep -o 'http[^"]*8000[^"]*'
```
If empty, rebuild with the correct `--build-arg`.

### CORS error in browser console

Set `ALLOWED_ORIGINS` in `.env` to include your React app's URL, then:
```bash
docker compose restart backend
```
