# Complete Azure Deployment Guide — English Tutor App

**Audience:** Developer deploying for the first time  
**What gets deployed:** FastAPI backend + React web frontend + PostgreSQL database  
**Estimated cost:** ~$25–40/month (minimal setup)  
**Estimated time:** 2–3 hours (first time)

---

## Architecture Overview

```
Internet Users
      │
      ▼
┌─────────────────────────────────────────────────────────┐
│                  AZURE CLOUD                             │
│                                                          │
│  ┌──────────────────────┐   ┌──────────────────────┐   │
│  │  Azure Static Web    │   │  Azure Container App  │   │
│  │  Apps (React)        │   │  (FastAPI Backend)    │   │
│  │  react.yourdomain.com│   │  api.yourdomain.com   │   │
│  └──────────────────────┘   └────────┬─────────────┘   │
│                                       │                  │
│                              ┌────────▼─────────────┐   │
│                              │  Azure PostgreSQL     │   │
│                              │  Flexible Server      │   │
│                              └──────────────────────┘   │
│                                                          │
│  (External services called by backend:)                  │
│  • Azure Speech (pronunciation scoring) — already setup  │
│  • Ollama — runs ON the backend container (optional)    │
└─────────────────────────────────────────────────────────┘
```

---

## Prerequisites

### 1. Install Azure CLI on your Mac

```bash
brew install azure-cli
az --version   # verify installation
az login       # opens browser — sign in with your Azure account
az account show  # confirm correct subscription
```

### 2. Install Docker Desktop

Download from https://www.docker.com/products/docker-desktop/  
Required to build and push container images.

```bash
docker --version   # verify
```

### 3. Set your resource names (edit these — must be globally unique)

```bash
# Edit these values — they must be unique across all of Azure
RESOURCE_GROUP="ankesh-english-tutor-rg"
LOCATION="eastus"
ACR_NAME="englishtutorregistry"          # Container registry — no hyphens, lowercase only
BACKEND_APP_NAME="english-tutor-api"
FRONTEND_APP_NAME="english-tutor-web"
POSTGRES_SERVER="english-tutor-db"
POSTGRES_USER="etadmin"
POSTGRES_PASSWORD="YourStr0ngP@ssword!"  # Change this!
POSTGRES_DB="english_tutor"
```

---

## Part 1 — Create Azure Infrastructure

### Step 1.1 — Create Resource Group

A resource group is a logical container for all your app's Azure resources.

```bash
az group create \
  --name $RESOURCE_GROUP \
  --location $LOCATION

# Verify
az group show --name $RESOURCE_GROUP
```

### Step 1.2 — Create Azure Container Registry (ACR)

This stores your Docker images (packaged app code).

```bash
az acr create \
  --resource-group $RESOURCE_GROUP \
  --name $ACR_NAME \
  --sku Basic \
  --admin-enabled true

# Get the login server URL (you'll need this later)
ACR_LOGIN_SERVER=$(az acr show \
  --name $ACR_NAME \
  --query loginServer \
  --output tsv)
echo "ACR Login Server: $ACR_LOGIN_SERVER"
# Example output: englishtutorregistry.azurecr.io
```

### Step 1.3 — Create Azure PostgreSQL Flexible Server

```bash
az postgres flexible-server create \
  --resource-group $RESOURCE_GROUP \
  --name $POSTGRES_SERVER \
  --location $LOCATION \
  --admin-user $POSTGRES_USER \
  --admin-password $POSTGRES_PASSWORD \
  --sku-name Standard_B1ms \
  --tier Burstable \
  --storage-size 32 \
  --version 16

# This takes 3–5 minutes. Wait for it to complete.
```

Create the database:

```bash
az postgres flexible-server db create \
  --resource-group $RESOURCE_GROUP \
  --server-name $POSTGRES_SERVER \
  --database-name $POSTGRES_DB
```

Allow Azure services to connect to PostgreSQL:

```bash
az postgres flexible-server firewall-rule create \
  --resource-group $RESOURCE_GROUP \
  --name $POSTGRES_SERVER \
  --rule-name AllowAzureServices \
  --start-ip-address 0.0.0.0 \
  --end-ip-address 0.0.0.0
```

Get the connection string (save this — you'll need it later):

```bash
POSTGRES_HOST=$(az postgres flexible-server show \
  --resource-group $RESOURCE_GROUP \
  --name $POSTGRES_SERVER \
  --query fullyQualifiedDomainName \
  --output tsv)

echo "Connection string:"
echo "postgresql+asyncpg://${POSTGRES_USER}:${POSTGRES_PASSWORD}@${POSTGRES_HOST}/${POSTGRES_DB}?sslmode=require"
```

### Step 1.4 — Create Container Apps Environment

This is the runtime environment for your backend container.

```bash
az containerapp env create \
  --name "english-tutor-env" \
  --resource-group $RESOURCE_GROUP \
  --location $LOCATION
```

---

## Part 2 — Build and Push Docker Images

### Step 2.1 — Create the Backend Dockerfile

Create `backend/Dockerfile` with this content:

```dockerfile
FROM python:3.12-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    espeak-ng \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install asyncpg for PostgreSQL
RUN pip install --no-cache-dir asyncpg greenlet

# Copy application code
COPY . .

# Expose port
EXPOSE 8000

# Start command
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Step 2.2 — Log in to Azure Container Registry

```bash
az acr login --name $ACR_NAME
```

### Step 2.3 — Build and Push Backend Image

```bash
cd ~/IdeaProjects/english-tutor/backend

# Build the Docker image
docker build -t $ACR_LOGIN_SERVER/english-tutor-backend:latest .

# Push to Azure Container Registry
docker push $ACR_LOGIN_SERVER/english-tutor-backend:latest

# Verify it was pushed
az acr repository show-tags \
  --name $ACR_NAME \
  --repository english-tutor-backend
```

### Step 2.4 — Build the React Frontend

```bash
cd ~/IdeaProjects/english-tutor/english-tutor-react

# Create production .env with your Azure backend URL
# (replace with your actual backend URL — you'll get this in Step 3)
echo "VITE_BACKEND_URL=https://english-tutor-api.YOURREGION.azurecontainerapps.io" > .env.production

# Build the React app
npm run build

# The built files are in: english-tutor-react/dist/
ls dist/
```

---

## Part 3 — Deploy the Backend

### Step 3.1 — Get ACR Credentials

```bash
ACR_USERNAME=$(az acr credential show \
  --name $ACR_NAME \
  --query username \
  --output tsv)

ACR_PASSWORD=$(az acr credential show \
  --name $ACR_NAME \
  --query "passwords[0].value" \
  --output tsv)
```

### Step 3.2 — Deploy Backend to Azure Container Apps

Replace `YOUR_AZURE_SPEECH_KEY` and `YOUR_SECRET_KEY` with your actual values:

```bash
az containerapp create \
  --name $BACKEND_APP_NAME \
  --resource-group $RESOURCE_GROUP \
  --environment "english-tutor-env" \
  --image "$ACR_LOGIN_SERVER/english-tutor-backend:latest" \
  --registry-server $ACR_LOGIN_SERVER \
  --registry-username $ACR_USERNAME \
  --registry-password $ACR_PASSWORD \
  --target-port 8000 \
  --ingress external \
  --min-replicas 1 \
  --max-replicas 3 \
  --cpu 0.5 \
  --memory 1Gi \
  --env-vars \
    "AZURE_SPEECH_KEY=YOUR_AZURE_SPEECH_KEY" \
    "AZURE_SPEECH_REGION=eastus" \
    "DATABASE_URL=postgresql+asyncpg://${POSTGRES_USER}:${POSTGRES_PASSWORD}@${POSTGRES_HOST}/${POSTGRES_DB}?sslmode=require" \
    "SECRET_KEY=generate_a_random_32_char_string_here" \
    "PASS_THRESHOLD=80" \
    "WHISPER_MODEL=base" \
    "APP_ENV=production" \
    "ALLOWED_ORIGINS=https://english-tutor-web.azurestaticapps.net"
```

> **Generate a secure SECRET_KEY:**
> ```bash
> python3 -c "import secrets; print(secrets.token_hex(32))"
> ```

### Step 3.3 — Get the Backend URL

```bash
BACKEND_URL=$(az containerapp show \
  --name $BACKEND_APP_NAME \
  --resource-group $RESOURCE_GROUP \
  --query "properties.configuration.ingress.fqdn" \
  --output tsv)

echo "Backend URL: https://$BACKEND_URL"
# Example: https://english-tutor-api.greenforest-abc123.eastus.azurecontainerapps.io
```

### Step 3.4 — Test the Backend

```bash
curl https://$BACKEND_URL/health
# Expected: {"status":"ok","version":"0.2.0"}

curl https://$BACKEND_URL/curriculum/level/1
# Expected: JSON array of 26 alphabet items
```

### Step 3.5 — Run Database Setup

Run the setup script inside the container to create tables and seed data:

```bash
az containerapp exec \
  --name $BACKEND_APP_NAME \
  --resource-group $RESOURCE_GROUP \
  --command "python scripts/setup_db.py"
```

If the `scripts/` folder is not in the container (it's in project root, not backend/), copy the script first or run it locally with the Azure DB URL:

```bash
# Run locally against the Azure DB
cd ~/IdeaProjects/english-tutor
DATABASE_URL="postgresql+asyncpg://${POSTGRES_USER}:${POSTGRES_PASSWORD}@${POSTGRES_HOST}/${POSTGRES_DB}?sslmode=require" \
  python scripts/setup_db.py
```

---

## Part 4 — Deploy the React Frontend

### Step 4.1 — Install Azure Static Web Apps CLI

```bash
npm install -g @azure/static-web-apps-cli
```

### Step 4.2 — Rebuild React with Correct Backend URL

```bash
cd ~/IdeaProjects/english-tutor/english-tutor-react

# Update .env.production with your actual backend URL
cat > .env.production << EOF
VITE_BACKEND_URL=https://$BACKEND_URL
EOF

# Rebuild with the correct URL
npm run build
```

### Step 4.3 — Create Azure Static Web App

```bash
az staticwebapp create \
  --name $FRONTEND_APP_NAME \
  --resource-group $RESOURCE_GROUP \
  --location "eastus2" \
  --sku Free
```

### Step 4.4 — Get Deployment Token

```bash
DEPLOY_TOKEN=$(az staticwebapp secrets list \
  --name $FRONTEND_APP_NAME \
  --query "properties.apiKey" \
  --output tsv)
```

### Step 4.5 — Deploy Frontend

```bash
cd ~/IdeaProjects/english-tutor/english-tutor-react

swa deploy dist/ \
  --deployment-token $DEPLOY_TOKEN \
  --env production
```

### Step 4.6 — Get Frontend URL

```bash
FRONTEND_URL=$(az staticwebapp show \
  --name $FRONTEND_APP_NAME \
  --resource-group $RESOURCE_GROUP \
  --query "defaultHostname" \
  --output tsv)

echo "Frontend URL: https://$FRONTEND_URL"
# Example: https://gentle-ocean-abc123.azurestaticapps.net
```

---

## Part 5 — Configure CORS

Update the backend to accept requests from your frontend domain:

```bash
az containerapp update \
  --name $BACKEND_APP_NAME \
  --resource-group $RESOURCE_GROUP \
  --set-env-vars \
    "ALLOWED_ORIGINS=https://$FRONTEND_URL"
```

> **Note:** The FastAPI app currently uses `allow_origins=["*"]`. For production, update `backend/app/main.py` to read from this env var:
> ```python
> import os
> origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",")
> app.add_middleware(CORSMiddleware, allow_origins=origins, ...)
> ```

---

## Part 6 — Configure React App for CORS-Free API Calls

Since the React app is served from `azurestaticapps.net` and the API is on `azurecontainerapps.io` (different domains), you need a proxy route or to call the backend directly via `VITE_BACKEND_URL`.

The React app already supports this via `src/constants/api.ts`:
```typescript
export const BACKEND_URL = import.meta.env.VITE_BACKEND_URL ?? '';
```

When `VITE_BACKEND_URL` is set to `https://english-tutor-api.xxx.azurecontainerapps.io`, all API calls go directly to the backend. ✅

---

## Part 7 — Verify Full Deployment

```bash
echo "=== Health Check ==="
curl https://$BACKEND_URL/health

echo ""
echo "=== Curriculum API ==="
curl https://$BACKEND_URL/curriculum/level/1 | python3 -m json.tool | head -20

echo ""
echo "=== Frontend ==="
curl -s -o /dev/null -w "%{http_code}" https://$FRONTEND_URL
# Expected: 200

echo ""
echo "=== URLs ==="
echo "Frontend: https://$FRONTEND_URL"
echo "Backend:  https://$BACKEND_URL"
echo "API Docs: https://$BACKEND_URL/docs"
```

Open your browser:
- **App:** `https://<your-frontend-url>`
- **API Docs:** `https://<your-backend-url>/docs`

---

## Part 8 — Custom Domain (Optional)

To use your own domain like `app.englishtutor.in`:

### Frontend custom domain

```bash
az staticwebapp hostname set \
  --name $FRONTEND_APP_NAME \
  --resource-group $RESOURCE_GROUP \
  --hostname app.englishtutor.in
```

Then add a CNAME record in your domain registrar:
```
Name:  app
Value: gentle-ocean-abc123.azurestaticapps.net
```

### Backend custom domain

```bash
az containerapp hostname add \
  --hostname api.englishtutor.in \
  --name $BACKEND_APP_NAME \
  --resource-group $RESOURCE_GROUP

# Bind with auto-TLS certificate
az containerapp hostname bind \
  --hostname api.englishtutor.in \
  --name $BACKEND_APP_NAME \
  --resource-group $RESOURCE_GROUP \
  --validation-method CNAME
```

Add CNAME in your domain registrar:
```
Name:  api
Value: english-tutor-api.greenforest-abc123.eastus.azurecontainerapps.io
```

---

## Part 9 — Redeployment (After Code Changes)

Every time you change code:

### Backend redeployment

```bash
cd ~/IdeaProjects/english-tutor/backend

# Rebuild and push new image
docker build -t $ACR_LOGIN_SERVER/english-tutor-backend:latest .
docker push $ACR_LOGIN_SERVER/english-tutor-backend:latest

# Update the container app (pulls latest image)
az containerapp update \
  --name $BACKEND_APP_NAME \
  --resource-group $RESOURCE_GROUP \
  --image "$ACR_LOGIN_SERVER/english-tutor-backend:latest"
```

### Frontend redeployment

```bash
cd ~/IdeaProjects/english-tutor/english-tutor-react

npm run build

swa deploy dist/ \
  --deployment-token $DEPLOY_TOKEN \
  --env production
```

---

## Part 10 — Monitoring & Logs

### View backend logs (real-time)

```bash
az containerapp logs show \
  --name $BACKEND_APP_NAME \
  --resource-group $RESOURCE_GROUP \
  --follow
```

### View in Azure Portal

1. Go to https://portal.azure.com
2. Navigate to your Resource Group → `english-tutor-api`
3. Click **Log stream** in the left sidebar → live logs
4. Click **Metrics** → CPU, memory, request count charts

### Set up alerts (optional)

```bash
# Alert if backend returns >5% errors
az monitor metrics alert create \
  --name "backend-error-rate" \
  --resource-group $RESOURCE_GROUP \
  --scopes "/subscriptions/.../resourceGroups/$RESOURCE_GROUP/providers/Microsoft.App/containerApps/$BACKEND_APP_NAME" \
  --condition "avg Requests/Failed > 5" \
  --window-size 5m \
  --evaluation-frequency 1m \
  --action-group "your-action-group-id"
```

---

## Cost Estimate (Monthly)

| Service | Tier | Monthly Cost |
|---|---|---|
| Container Apps (backend) | Consumption (pay-per-use) | ~$5–15 |
| Static Web Apps (frontend) | Free tier | $0 |
| PostgreSQL Flexible Server | Burstable B1ms | ~$15 |
| Container Registry | Basic | ~$5 |
| Azure Speech (pronunciation) | F0 free tier | $0 |
| **Total** | | **~$25–35/month** |

> The Azure free account's **$200 credit** (valid 30 days) covers the first month completely.

---

## Environment Variables Reference

Set all these on the backend Container App:

| Variable | Description | Example |
|---|---|---|
| `DATABASE_URL` | PostgreSQL connection string | `postgresql+asyncpg://etadmin:pass@server.postgres.database.azure.com/english_tutor?sslmode=require` |
| `AZURE_SPEECH_KEY` | Your Azure Speech API key | `4xSqRLq3E9BA...` |
| `AZURE_SPEECH_REGION` | Azure region | `eastus` |
| `SECRET_KEY` | JWT signing key (32+ chars random) | `a3f7b2c9d1e8...` |
| `APP_ENV` | Environment flag | `production` |
| `PASS_THRESHOLD` | Score % to unlock next level | `80` |
| `WHISPER_MODEL` | Whisper model size | `base` |
| `ALLOWED_ORIGINS` | Frontend domain for CORS | `https://gentle-ocean.azurestaticapps.net` |
| `OPENAI_API_KEY` | Optional — for LLM feedback | `sk-...` |
| `OLLAMA_BASE_URL` | Optional — only if running Ollama | `http://localhost:11434` |

> **Security note:** Never commit these values to git. Use Azure Container Apps secrets or Azure Key Vault for production.

---

## Deployment Checklist

Before sharing with real users:

- [ ] `curl https://$BACKEND_URL/health` returns `{"status":"ok"}`
- [ ] `curl https://$BACKEND_URL/curriculum/level/1` returns 26 items
- [ ] Login and register work on the frontend
- [ ] Microphone recording + pronunciation scoring works
- [ ] "Hear Correct Pronunciation" button plays audio
- [ ] CORS is restricted to your frontend domain (not `["*"]`)
- [ ] `SECRET_KEY` is random and not the default value
- [ ] HTTPS is active on both frontend and backend (Azure provides this automatically)
- [ ] Azure quota file `.azure_quota.json` is writable inside the container
- [ ] Database tables are created and seeded (`setup_db.py` ran successfully)

---

## Troubleshooting

### Backend won't start

```bash
# Check logs
az containerapp logs show --name $BACKEND_APP_NAME --resource-group $RESOURCE_GROUP

# Common issues:
# 1. DATABASE_URL format wrong — must use asyncpg driver
# 2. Greenlet not installed — add to requirements.txt
# 3. ffmpeg not in Docker image — check Dockerfile
```

### 503 from pronunciation endpoint

```bash
# Check if AZURE_SPEECH_KEY is set correctly
az containerapp show \
  --name $BACKEND_APP_NAME \
  --resource-group $RESOURCE_GROUP \
  --query "properties.template.containers[0].env"
```

### Frontend shows blank page

```bash
# Check if VITE_BACKEND_URL was set before build
# Rebuild with correct URL
cd english-tutor-react
echo "VITE_BACKEND_URL=https://$BACKEND_URL" > .env.production
npm run build
swa deploy dist/ --deployment-token $DEPLOY_TOKEN --env production
```

### Database connection error

```bash
# Test PostgreSQL connectivity from local machine
psql "postgresql://$POSTGRES_USER:$POSTGRES_PASSWORD@$POSTGRES_HOST/$POSTGRES_DB?sslmode=require"

# If firewall blocks: add your IP
az postgres flexible-server firewall-rule create \
  --resource-group $RESOURCE_GROUP \
  --name $POSTGRES_SERVER \
  --rule-name AllowMyIP \
  --start-ip-address $(curl -s ifconfig.me) \
  --end-ip-address $(curl -s ifconfig.me)
```

### CORS errors in browser

Check browser console. If you see:
```
Access to fetch at 'https://api...' from origin 'https://web...' has been blocked by CORS
```

Update backend ALLOWED_ORIGINS env var and redeploy.

---

## Summary

```
Step 1: az group create        → Create resource group
Step 2: az acr create          → Create container registry
Step 3: az postgres create     → Create database
Step 4: az containerapp env create → Create runtime environment
Step 5: docker build + push    → Package backend
Step 6: az containerapp create → Deploy backend
Step 7: run setup_db.py        → Create DB tables + seed data
Step 8: npm run build          → Build React app
Step 9: swa deploy             → Deploy frontend
Step 10: Test URLs             → Verify everything works
```

**Total commands to run: ~25**  
**Total time (first deployment): 2–3 hours**  
**Total time (subsequent redeployments): ~10 minutes**
