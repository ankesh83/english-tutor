# Cloud Deployment Guide — English Tutor App on Azure

## First: Do You Need Cloud Deployment?

### If you only use the app yourself (locally)
```
NO cloud needed.
Run backend on your Mac → open browser → use the app.
```

### If you want others to use it (family, students, users)
```
YES — cloud is required.
Their phones/laptops can't reach your Mac.
Backend must be on a server with a public IP address.
```

### If you build an Android app
```
YES — cloud is mandatory.
Android app connects to BACKEND_URL = "https://api.yourdomain.com"
Your Mac's IP changes, goes offline, is behind a firewall.
The cloud server is always on, always reachable.
```

**Simple rule:** If anyone other than you uses the app → deploy to cloud.

---

## Architecture: What Goes Where

```
┌─────────────────────────────────────────────────────────┐
│                    USERS (worldwide)                      │
│  Android App    Browser (Streamlit)    iOS App (future)  │
└────────┬─────────────────┬────────────────────┬──────────┘
         │                 │                    │
         │      HTTPS (port 443)                │
         ▼                 ▼                    ▼
┌─────────────────────────────────────────────────────────┐
│              AZURE CLOUD (always online)                  │
│                                                           │
│  ┌─────────────────────────────────────────────────┐    │
│  │  Azure Container Instance or App Service         │    │
│  │                                                   │    │
│  │  FastAPI Backend (port 8000)                      │    │
│  │  ├── /auth/*     ← login, register               │    │
│  │  ├── /users/*    ← progress, XP                  │    │
│  │  ├── /pronunciation/assess  ← scoring             │    │
│  │  ├── /pronunciation/tts     ← hear button         │    │
│  │  └── /conversation/turn     ← Level 8             │    │
│  └─────────────────────────────────────────────────┘    │
│                          │                               │
│  ┌───────────────────┐   │   ┌────────────────────────┐ │
│  │  Azure PostgreSQL │◄──┘   │  Azure Speech Service  │ │
│  │  (database)       │       │  (already using F0 key)│ │
│  └───────────────────┘       └────────────────────────┘ │
│                                                           │
│  ┌─────────────────────────────────────────────────┐    │
│  │  Streamlit Frontend (port 8501) — optional       │    │
│  │  (Only needed for browser users — Android        │    │
│  │   users don't need this)                         │    │
│  └─────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────┘
```

---

## Option A — Recommended for Beginners: Azure Container Apps

**Best for:** First-time cloud deployment, automatic scaling, managed infrastructure.

**Cost:** ~$5–15/month for low traffic (free tier available)

### Step 1 — Install Azure CLI on your Mac

```bash
brew install azure-cli
az login
# Opens browser → sign in with your Azure account
az account show   # Confirm you're logged in
```

### Step 2 — Create a Resource Group

A resource group is a logical container for all your app's resources.

```bash
az group create \
  --name english-tutor-rg \
  --location eastus

# Verify:
az group list --output table
```

### Step 3 — Create Azure Container Registry (ACR)

This stores your Docker images (packaged app).

```bash
az acr create \
  --resource-group english-tutor-rg \
  --name englishtutorregistry \
  --sku Basic \
  --admin-enabled true

# Get the login server name:
az acr show --name englishtutorregistry --query loginServer
# Output: englishtutorregistry.azurecr.io
```

### Step 4 — Create Dockerfiles

You need two Dockerfiles — one for the backend, one for the frontend.

**`backend/Dockerfile`** (already exists in docker-compose but create this):
```dockerfile
FROM python:3.12-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    espeak-ng ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**`frontend/Dockerfile`**:
```dockerfile
FROM python:3.12-slim

WORKDIR /app
COPY requirements-frontend.txt .
RUN pip install --no-cache-dir streamlit requests

COPY . .

EXPOSE 8501
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
```

### Step 5 — Build and Push Docker Images

```bash
# Login to your container registry
az acr login --name englishtutorregistry

# Build backend image
cd ~/IdeaProjects/english-tutor/backend
docker build -t englishtutorregistry.azurecr.io/english-tutor-backend:latest .
docker push englishtutorregistry.azurecr.io/english-tutor-backend:latest

# Build frontend image
cd ~/IdeaProjects/english-tutor/frontend
docker build -t englishtutorregistry.azurecr.io/english-tutor-frontend:latest .
docker push englishtutorregistry.azurecr.io/english-tutor-frontend:latest

# Verify images are in registry:
az acr repository list --name englishtutorregistry --output table
```

### Step 6 — Create Azure PostgreSQL Database

```bash
az postgres flexible-server create \
  --resource-group english-tutor-rg \
  --name english-tutor-db \
  --location eastus \
  --admin-user englishtutoradmin \
  --admin-password "YourStrongPassword123!" \
  --sku-name Standard_B1ms \
  --tier Burstable \
  --storage-size 32

# Create the database:
az postgres flexible-server db create \
  --resource-group english-tutor-rg \
  --server-name english-tutor-db \
  --database-name english_tutor

# Allow Azure services to connect:
az postgres flexible-server firewall-rule create \
  --resource-group english-tutor-rg \
  --name english-tutor-db \
  --rule-name AllowAzureServices \
  --start-ip-address 0.0.0.0 \
  --end-ip-address 0.0.0.0
```

**Note your connection string:**
```
postgresql+asyncpg://englishtutoradmin:YourStrongPassword123!@english-tutor-db.postgres.database.azure.com/english_tutor
```

### Step 7 — Deploy Backend to Azure Container Apps

```bash
# Create Container Apps environment:
az containerapp env create \
  --name english-tutor-env \
  --resource-group english-tutor-rg \
  --location eastus

# Get ACR credentials:
ACR_USERNAME=$(az acr credential show --name englishtutorregistry --query username -o tsv)
ACR_PASSWORD=$(az acr credential show --name englishtutorregistry --query passwords[0].value -o tsv)

# Deploy backend:
az containerapp create \
  --name english-tutor-backend \
  --resource-group english-tutor-rg \
  --environment english-tutor-env \
  --image englishtutorregistry.azurecr.io/english-tutor-backend:latest \
  --registry-server englishtutorregistry.azurecr.io \
  --registry-username $ACR_USERNAME \
  --registry-password $ACR_PASSWORD \
  --target-port 8000 \
  --ingress external \
  --min-replicas 1 \
  --max-replicas 3 \
  --env-vars \
    AZURE_SPEECH_KEY="your_azure_speech_key" \
    AZURE_SPEECH_REGION="eastus" \
    DATABASE_URL="postgresql+asyncpg://englishtutoradmin:YourStrongPassword123!@english-tutor-db.postgres.database.azure.com/english_tutor" \
    SECRET_KEY="your_random_32_char_secret_key" \
    PASS_THRESHOLD="80" \
    WHISPER_MODEL="base" \
    APP_ENV="production"

# Get the backend URL:
az containerapp show \
  --name english-tutor-backend \
  --resource-group english-tutor-rg \
  --query properties.configuration.ingress.fqdn \
  --output tsv
# Output: english-tutor-backend.azurecontainerapps.io
```

### Step 8 — Run Database Migrations in Cloud

```bash
# SSH into running container to run setup_db.py:
az containerapp exec \
  --name english-tutor-backend \
  --resource-group english-tutor-rg \
  --command "python scripts/setup_db.py"
```

### Step 9 — Deploy Frontend (Optional — only for browser users)

```bash
az containerapp create \
  --name english-tutor-frontend \
  --resource-group english-tutor-rg \
  --environment english-tutor-env \
  --image englishtutorregistry.azurecr.io/english-tutor-frontend:latest \
  --registry-server englishtutorregistry.azurecr.io \
  --registry-username $ACR_USERNAME \
  --registry-password $ACR_PASSWORD \
  --target-port 8501 \
  --ingress external \
  --min-replicas 1 \
  --env-vars \
    BACKEND_URL="https://english-tutor-backend.azurecontainerapps.io"
```

### Step 10 — Verify Everything Works

```bash
# Test backend health:
curl https://english-tutor-backend.azurecontainerapps.io/health
# Expected: {"status":"ok","version":"0.2.0"}

# Test TTS:
curl "https://english-tutor-backend.azurecontainerapps.io/pronunciation/tts?text=apple" \
  --output test.wav

# Test auth:
curl -X POST https://english-tutor-backend.azurecontainerapps.io/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"testuser","display_name":"Test","password":"test123"}'
```

---

## Option B — Azure App Service (Simpler, No Docker)

If Docker feels complex, App Service can deploy directly from your GitHub repo.

### Step 1 — Push code to GitHub

```bash
cd ~/IdeaProjects/english-tutor
git init
git add .
git commit -m "Initial deployment"
git remote add origin https://github.com/YOUR_USERNAME/english-tutor.git
git push -u origin main
```

### Step 2 — Create App Service Plan

```bash
az appservice plan create \
  --name english-tutor-plan \
  --resource-group english-tutor-rg \
  --is-linux \
  --sku B1   # Basic tier ~$13/month
```

### Step 3 — Create Web App

```bash
az webapp create \
  --resource-group english-tutor-rg \
  --plan english-tutor-plan \
  --name english-tutor-api \
  --runtime "PYTHON:3.12" \
  --startup-file "cd backend && uvicorn app.main:app --host 0.0.0.0 --port 8000"
```

### Step 4 — Set Environment Variables

```bash
az webapp config appsettings set \
  --resource-group english-tutor-rg \
  --name english-tutor-api \
  --settings \
    AZURE_SPEECH_KEY="your_key" \
    AZURE_SPEECH_REGION="eastus" \
    DATABASE_URL="postgresql+asyncpg://..." \
    SECRET_KEY="your_secret" \
    APP_ENV="production"
```

### Step 5 — Connect GitHub for Auto-Deploy

```bash
az webapp deployment source config \
  --resource-group english-tutor-rg \
  --name english-tutor-api \
  --repo-url https://github.com/YOUR_USERNAME/english-tutor \
  --branch main \
  --manual-integration
```

Every `git push` to `main` → Azure automatically redeploys. This is called **CI/CD (Continuous Integration/Continuous Deployment)**.

---

## How Code Changes Get Deployed — The Full Journey

### Without CI/CD (manual — Option A)
```
You write code on Mac
       ↓
Run: docker build (packages your app into an image)
       ↓
Run: docker push (uploads image to Azure Container Registry)
       ↓
Run: az containerapp update (Azure pulls new image)
       ↓
Azure restarts containers with new code (~2 minutes)
       ↓
Users see the change
```

### With CI/CD (automatic — Option B)
```
You write code on Mac
       ↓
git push to GitHub
       ↓
GitHub detects new commit
       ↓
Azure App Service auto-pulls and redeploys (~3-5 minutes)
       ↓
Users see the change
```

**CI/CD is the professional standard.** You just push code and it deploys itself.

---

## Android App + Cloud — How They Connect

```
Android App (on user's phone)
       │
       │  HTTPS request to:
       │  "https://english-tutor-backend.azurecontainerapps.io"
       │
       ▼
Azure Cloud Backend (always running)
       │
       ├── Processes pronunciation audio
       ├── Calls Azure Speech API
       ├── Returns score to the phone
       └── Saves progress to PostgreSQL
```

**Yes, cloud is mandatory for the Android app.** Here's why:

| Scenario | Works? | Why |
|---|---|---|
| Android app → your Mac (local) | ❌ No | Your Mac is behind WiFi/firewall, not reachable from internet |
| Android app → Azure cloud | ✅ Yes | Azure server has a fixed public IP, always reachable |
| Android app → localhost | ❌ No | `localhost` means the phone itself, not your Mac |
| Android app → your Mac's local IP (192.168.x.x) | ⚠️ Only on same WiFi | Not usable for real users |

---

## Environment Variables Reference (Production)

Set all of these in Azure before going live:

```bash
# Core
SECRET_KEY=<generate with: python -c "import secrets; print(secrets.token_hex(32))">
APP_ENV=production
PASS_THRESHOLD=80

# Database (Azure PostgreSQL)
DATABASE_URL=postgresql+asyncpg://USER:PASSWORD@HOST/english_tutor

# Azure Speech (your existing key)
AZURE_SPEECH_KEY=<your key from .env>
AZURE_SPEECH_REGION=eastus

# LLM (optional — use OpenAI in cloud, not Ollama)
OPENAI_API_KEY=<optional>
OPENAI_MODEL=gpt-4o-mini

# Whisper
WHISPER_MODEL=base

# CORS — restrict to your app's domain
ALLOWED_ORIGINS=https://english-tutor-frontend.azurecontainerapps.io,https://yourdomain.com
```

**Note:** Do NOT use Ollama in the cloud — it requires a GPU server which is expensive. Use OpenAI API instead for LLM feedback in production.

---

## Cost Estimate (Azure, Monthly)

| Service | Tier | Monthly Cost |
|---|---|---|
| Azure Container Apps (backend) | Consumption plan | $0–5 (pay per request) |
| Azure Container Apps (frontend) | Consumption plan | $0–3 |
| Azure PostgreSQL | Burstable B1ms | ~$15 |
| Azure Container Registry | Basic | ~$5 |
| Azure Speech (pronunciation) | F0 free tier | $0 (5 hrs/month) |
| **Total** | | **~$20–25/month** |

For a small app with <100 daily users, you can keep costs under $25/month. The Azure free account's $200 credit covers the first ~8 months.

---

## Custom Domain (Optional)

After deployment, your backend URL is:
`https://english-tutor-backend.azurecontainerapps.io`

To use your own domain like `api.englishtutor.app`:

```bash
# 1. Buy a domain (~$10/year) from GoDaddy, Namecheap, etc.

# 2. Add custom domain to Container App:
az containerapp hostname add \
  --hostname api.englishtutor.app \
  --name english-tutor-backend \
  --resource-group english-tutor-rg

# 3. Add a CNAME record in your domain registrar:
#    Name: api
#    Value: english-tutor-backend.azurecontainerapps.io

# 4. Azure auto-provisions HTTPS certificate (free via Let's Encrypt)
az containerapp hostname bind \
  --hostname api.englishtutor.app \
  --name english-tutor-backend \
  --resource-group english-tutor-rg \
  --validation-method CNAME
```

---

## Monitoring & Logs

### View live logs
```bash
az containerapp logs show \
  --name english-tutor-backend \
  --resource-group english-tutor-rg \
  --follow   # real-time streaming
```

### View in Azure Portal
1. Go to portal.azure.com
2. Open your Resource Group → Container App
3. Click **Log stream** (left sidebar) → live logs
4. Click **Metrics** → CPU, memory, request count charts

---

## Deployment Checklist

Before going live with real users:

- [ ] Backend deployed and `/health` returns 200
- [ ] Database connected and `setup_db.py` run in cloud
- [ ] All environment variables set (no hardcoded secrets)
- [ ] CORS restricted to your domain (not `["*"]`)
- [ ] HTTPS working (Azure provides this automatically)
- [ ] Azure Speech key working (test `/pronunciation/tts?text=hello`)
- [ ] Auth working (test register + login)
- [ ] Pronunciation scoring working (test `/pronunciation/assess`)
- [ ] Android app `BACKEND_URL` updated to cloud URL
- [ ] Tested on real Android device over mobile data (not WiFi)

---

## Summary

| Question | Answer |
|---|---|
| Do I need cloud if I only use it myself? | No — run locally |
| Do I need cloud for Android users? | Yes — mandatory |
| Which Azure service to use? | Container Apps (easiest) |
| How does code get deployed? | Docker → ACR → Container App OR GitHub → App Service |
| Does the Android app talk to Azure? | Yes — directly via HTTPS REST |
| Is Azure Speech already in the cloud? | Yes — you're already using it (F0 key) |
| Monthly cost for small app? | ~$20–25 |
| Time to deploy first version? | 1–2 days following this guide |
