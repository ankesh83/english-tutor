# Hybrid Deployment Plan — Local Backend + Azure Frontend via Tailscale Funnel

**Goal:** Run everything heavy (PostgreSQL, Ollama, FastAPI) on your Mac for free.  
Only the React UI lives on Azure (free tier). No DNS purchase needed.  
Tailscale Funnel gives your Mac a permanent public HTTPS URL.

---

## Architecture

```
                    INTERNET USERS
                         │
                         │ HTTPS
                         ▼
              ┌─────────────────────┐
              │  Azure Static Web   │  ← FREE tier
              │  Apps (React UI)    │  ← your-app.azurestaticapps.net
              └──────────┬──────────┘
                         │
                         │ HTTPS API calls to Tailscale URL
                         │ https://your-mac.tail1234.ts.net
                         ▼
              ┌─────────────────────────────────────┐
              │          YOUR MAC (local)            │
              │                                      │
              │  Tailscale Funnel                    │
              │  (port 8000 → public HTTPS)          │
              │             │                        │
              │             ▼                        │
              │  FastAPI Backend (port 8000)         │
              │             │                        │
              │    ┌────────┴────────┐               │
              │    │                 │               │
              │    ▼                 ▼               │
              │  PostgreSQL       Ollama             │
              │  (port 5432)    (port 11434)         │
              │                                      │
              └─────────────────────────────────────┘
```

**Cost breakdown:**
| Component | Hosting | Cost |
|---|---|---|
| FastAPI backend | Your Mac | $0 |
| PostgreSQL | Your Mac | $0 |
| Ollama + Llama 3.1 | Your Mac | $0 |
| Azure Speech API | Azure (F0 free tier) | $0 |
| Tailscale Funnel | Tailscale (free plan) | $0 |
| React frontend | Azure Static Web Apps (free) | $0 |
| **Total** | | **$0/month** |

**Tradeoffs to understand:**
- ✅ Zero cost
- ✅ Full control of your data (stays on your machine)
- ✅ No Azure compute costs
- ⚠️ App goes down when your Mac sleeps or reboots
- ⚠️ Upload speed depends on your home internet
- ⚠️ Tailscale Funnel URL changes if you reinstall (stable otherwise)
- ⚠️ Not suitable for >50 concurrent users

---

## Part 1 — Install and Configure Tailscale

### 1.1 Install Tailscale

```bash
# Install via Homebrew
brew install tailscale

# OR download the Mac app from:
# https://tailscale.com/download/mac
```

### 1.2 Create a Tailscale Account

1. Go to https://tailscale.com
2. Sign up with Google or GitHub (free)
3. Tailscale free plan includes up to 3 devices and Funnel

### 1.3 Connect your Mac

```bash
# Start Tailscale
sudo tailscale up

# This opens a browser — log in with your Tailscale account
# Your Mac gets a Tailscale IP like: 100.x.x.x
# and a hostname like: your-mac.tail1234.ts.net

# Verify
tailscale status
tailscale ip -4    # shows your Tailscale IP
```

### 1.4 Enable Tailscale Funnel

Funnel exposes a local port to the public internet via HTTPS.

```bash
# Enable Funnel for the backend (port 8000)
sudo tailscale funnel 8000

# Tailscale will show you your public URL:
# https://your-mac.tail1234.ts.net
# This URL is permanent as long as you keep Tailscale installed.
```

**Verify Funnel is active:**
```bash
tailscale funnel status
# Should show: port 8000 → https://your-mac.tail1234.ts.net
```

### 1.5 Get your permanent Funnel URL

```bash
# Get the hostname
tailscale funnel status | grep "https://"
# Example: https://ankesh-macbook.tail6bc4a.ts.net

# Save this — you'll use it as VITE_BACKEND_URL in the React app
TAILSCALE_URL="https://ankesh-macbook.tail6bc4a.ts.net"
```

---

## Part 2 — Set Up PostgreSQL on your Mac

### Option A: Via Homebrew (recommended — runs as a background service)

```bash
# Install PostgreSQL 16
brew install postgresql@16

# Start PostgreSQL as a background service (auto-starts on login)
brew services start postgresql@16

# Add postgres to PATH
echo 'export PATH="/opt/homebrew/opt/postgresql@16/bin:$PATH"' >> ~/.zshrc
source ~/.zshrc

# Verify
psql --version
```

Create the database and user:

```bash
# Connect as your Mac user (default admin)
psql postgres

# Run inside psql:
CREATE USER etadmin WITH PASSWORD 'local_dev_password';
CREATE DATABASE english_tutor OWNER etadmin;
GRANT ALL PRIVILEGES ON DATABASE english_tutor TO etadmin;
\q
```

Test connection:
```bash
psql "postgresql://etadmin:local_dev_password@localhost:5432/english_tutor"
# Should connect successfully
\q
```

Update `.env` to use local PostgreSQL:
```env
DATABASE_URL=postgresql+asyncpg://etadmin:local_dev_password@localhost:5432/english_tutor
```

### Option B: Via Docker (if you prefer containerised PostgreSQL)

```bash
# Start PostgreSQL in Docker
docker run -d \
  --name english-tutor-postgres \
  --restart unless-stopped \
  -e POSTGRES_USER=etadmin \
  -e POSTGRES_PASSWORD=local_dev_password \
  -e POSTGRES_DB=english_tutor \
  -p 5432:5432 \
  postgres:16-alpine

# Verify
docker ps | grep postgres
```

---

## Part 3 — Set Up Ollama (already done)

You already have Ollama running with `llama3.1:8b`. Just make sure it auto-starts:

```bash
# Check Ollama is running
curl http://localhost:11434/api/tags | python3 -m json.tool

# Enable Ollama to start at login (if not already)
# Open System Settings → General → Login Items
# Add: /Applications/Ollama.app

# Or run as a background service:
brew services start ollama   # if installed via brew
```

Update `.env` to confirm Ollama settings:
```env
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1:8b
```

---

## Part 4 — Configure the Backend for Tailscale Funnel

### 4.1 Update CORS to accept the Azure frontend URL

When the React app runs on Azure (`your-app.azurestaticapps.net`) and calls your Mac backend via Tailscale, CORS must be configured.

Update `.env`:
```env
ALLOWED_ORIGINS=https://your-app.azurestaticapps.net,http://localhost:3000
```

Update `backend/app/main.py` to read CORS from env var:

```python
import os

origins = os.getenv(
    "ALLOWED_ORIGINS",
    "http://localhost:3000,http://localhost:8501"
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in origins],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### 4.2 Make sure the backend binds to all interfaces

When running with Tailscale Funnel, uvicorn must listen on `0.0.0.0` (all interfaces), not just `127.0.0.1`:

```bash
# From the backend/ directory:
cd ~/IdeaProjects/english-tutor/backend
source ../.venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

> **Note:** Tailscale Funnel handles HTTPS termination. Your backend only needs HTTP on port 8000. Tailscale adds HTTPS automatically.

### 4.3 Test the backend via Tailscale URL

```bash
# Test health check via the public Tailscale URL
curl https://ankesh-macbook.tail6bc4a.ts.net/health
# Expected: {"status":"ok","version":"0.2.0"}

# Test curriculum API
curl https://ankesh-macbook.tail6bc4a.ts.net/curriculum/level/1
# Expected: JSON array
```

---

## Part 5 — Deploy React Frontend to Azure

### 5.1 Build React with Tailscale Backend URL

```bash
cd ~/IdeaProjects/english-tutor/english-tutor-react

# Set the Tailscale URL as the backend
cat > .env.production << EOF
VITE_BACKEND_URL=https://ankesh-macbook.tail6bc4a.ts.net
EOF

# Build
npm run build

# Verify the built app points to the correct URL
grep -r "tail" dist/   # Should show your Tailscale URL
```

### 5.2 Install Azure Static Web Apps CLI

```bash
npm install -g @azure/static-web-apps-cli
```

### 5.3 Create Azure Static Web App (Azure Portal — GUI method)

1. Go to https://portal.azure.com
2. Click **"Create a resource"** → search **"Static Web App"**
3. Fill in:
   - **Subscription:** Your subscription
   - **Resource group:** Create new → `english-tutor-rg`
   - **Name:** `english-tutor-web`
   - **Plan type:** **Free**
   - **Region:** East US 2
   - **Source:** Other (we'll deploy manually, not from GitHub)
4. Click **Review + Create** → **Create**

### 5.4 Get Deployment Token

```bash
# After creation, get the deployment token
az login   # if not already logged in

DEPLOY_TOKEN=$(az staticwebapp secrets list \
  --name english-tutor-web \
  --resource-group english-tutor-rg \
  --query "properties.apiKey" \
  --output tsv)

echo "Token: $DEPLOY_TOKEN"
```

### 5.5 Deploy Frontend

```bash
cd ~/IdeaProjects/english-tutor/english-tutor-react

swa deploy dist/ \
  --deployment-token $DEPLOY_TOKEN \
  --env production
```

### 5.6 Get your Frontend URL

```bash
FRONTEND_URL=$(az staticwebapp show \
  --name english-tutor-web \
  --resource-group english-tutor-rg \
  --query "defaultHostname" \
  --output tsv)

echo "Frontend: https://$FRONTEND_URL"
# Example: https://gentle-ocean-abc123.azurestaticapps.net
```

### 5.7 Add Frontend URL to Backend CORS

Update `.env` on your Mac:
```env
ALLOWED_ORIGINS=https://gentle-ocean-abc123.azurestaticapps.net,http://localhost:3000
```

Restart the backend:
```bash
pkill -f uvicorn
cd ~/IdeaProjects/english-tutor/backend
source ../.venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload &
```

---

## Part 6 — Keep the Mac Backend Running

The biggest challenge with a local backend: your Mac must stay awake and the backend must auto-restart.

### 6.1 Prevent Mac from sleeping

```bash
# Option A: Use caffeinate (keep awake while terminal is open)
caffeinate -i &   # -i = prevent idle sleep

# Option B: System Settings → Displays → Turn display off after: Never
# System Settings → Battery → Prevent automatic sleeping when display is off ← Turn ON

# Option C: Use a LaunchAgent to run caffeinate permanently (recommended)
```

Create a permanent no-sleep LaunchAgent:

```bash
cat > ~/Library/LaunchAgents/com.english-tutor.nosleep.plist << 'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.english-tutor.nosleep</string>
    <key>ProgramArguments</key>
    <array>
        <string>/usr/bin/caffeinate</string>
        <string>-i</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
</dict>
</plist>
EOF

launchctl load ~/Library/LaunchAgents/com.english-tutor.nosleep.plist
```

### 6.2 Auto-start the backend on login

Create a LaunchAgent for the FastAPI backend:

```bash
cat > ~/Library/LaunchAgents/com.english-tutor.backend.plist << 'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.english-tutor.backend</string>
    <key>ProgramArguments</key>
    <array>
        <string>/Users/a0k08gv/IdeaProjects/english-tutor/.venv/bin/uvicorn</string>
        <string>app.main:app</string>
        <string>--host</string>
        <string>0.0.0.0</string>
        <string>--port</string>
        <string>8000</string>
    </array>
    <key>WorkingDirectory</key>
    <string>/Users/a0k08gv/IdeaProjects/english-tutor/backend</string>
    <key>EnvironmentVariables</key>
    <dict>
        <key>PATH</key>
        <string>/usr/local/bin:/usr/bin:/bin:/opt/homebrew/bin</string>
    </dict>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>StandardOutPath</key>
    <string>/tmp/english-tutor-backend.log</string>
    <key>StandardErrorPath</key>
    <string>/tmp/english-tutor-backend-error.log</string>
</dict>
</plist>
EOF

launchctl load ~/Library/LaunchAgents/com.english-tutor.backend.plist
```

### 6.3 Verify auto-start works

```bash
# Check if backend LaunchAgent is running
launchctl list | grep english-tutor

# Check backend logs
tail -f /tmp/english-tutor-backend.log

# Reboot Mac and test
curl https://ankesh-macbook.tail6bc4a.ts.net/health
```

### 6.4 Make sure Tailscale Funnel persists

Tailscale Funnel persists across reboots automatically. Just ensure:
- Tailscale app is in your **Login Items** (System Settings → General → Login Items)
- Funnel is re-enabled after Tailscale updates:

```bash
# Run this once; Tailscale remembers it
sudo tailscale funnel 8000
```

---

## Part 7 — Security Considerations

Since your backend is public on the internet via Tailscale:

### 7.1 Rate limiting (basic protection)

Add to `backend/requirements.txt`:
```
slowapi>=0.1.9
```

Add to `backend/app/main.py`:
```python
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# On auth endpoints:
@router.post("/login")
@limiter.limit("10/minute")
async def login(...):
```

### 7.2 Firewall — Tailscale only

Tailscale Funnel handles external access. For extra safety, block direct port 8000 access from outside:

```bash
# Allow only Tailscale traffic on port 8000
# macOS firewall settings → Block all incoming except Tailscale
# Or use pf (macOS firewall) — optional, Tailscale already handles this
```

### 7.3 Change SECRET_KEY from default

```bash
# Generate a secure key
python3 -c "import secrets; print(secrets.token_hex(32))"
# Paste this into .env as SECRET_KEY
```

### 7.4 Audio data stays on your Mac

One major privacy benefit: all audio recordings from children are processed locally by Azure Speech (API call — audio not retained by Azure) and the WAV file is deleted immediately after scoring. Nothing is stored in a cloud database.

---

## Part 8 — Full Startup Checklist

Every time you want the app available (or set these to auto-start):

```bash
# 1. Tailscale is running (check menu bar icon)
tailscale status

# 2. Tailscale Funnel is active
tailscale funnel status

# 3. PostgreSQL is running
brew services list | grep postgresql   # should say "started"

# 4. Ollama is running
curl http://localhost:11434/api/tags

# 5. Backend is running
curl http://localhost:8000/health

# 6. Backend is reachable via Tailscale
curl https://ankesh-macbook.tail6bc4a.ts.net/health
# Expected: {"status":"ok"}

# 7. Frontend is live
# Open: https://gentle-ocean-abc123.azurestaticapps.net
```

---

## Part 9 — Redeployment Workflow

### When you change backend code:

```bash
# Backend auto-reloads if started with --reload flag
# OR restart the LaunchAgent:
launchctl stop com.english-tutor.backend
launchctl start com.english-tutor.backend

# Check logs
tail -f /tmp/english-tutor-backend.log
```

### When you change React frontend code:

```bash
cd ~/IdeaProjects/english-tutor/english-tutor-react

npm run build

swa deploy dist/ \
  --deployment-token $DEPLOY_TOKEN \
  --env production

# Takes ~2 minutes to propagate globally
```

### When you change vocabulary/data files:

No redeployment needed — the backend reads JSON files from disk on each request. Just save the file and the change is live immediately.

---

## Part 10 — Migration Path to Full Cloud (When You're Ready)

When you're ready to stop relying on your Mac (e.g. for production with many users):

```
Current (Hybrid):
  Mac → Tailscale → React (Azure)

Future (Full Cloud):
  Azure Container App (FastAPI) → React (Azure Static Web)
  Azure PostgreSQL
```

The migration only requires:
1. Pushing the backend Docker image to Azure Container Registry
2. Deploying to Azure Container Apps
3. Updating `VITE_BACKEND_URL` in the React app from Tailscale URL to Azure URL
4. Rebuilding and redeploying the React frontend

Everything else (code, data files, database schema) stays identical.

---

## Quick Reference

| Item | Value |
|---|---|
| Tailscale Funnel URL | `https://your-mac.tailXXXX.ts.net` |
| Backend local URL | `http://localhost:8000` |
| PostgreSQL | `postgresql://etadmin:password@localhost:5432/english_tutor` |
| Ollama | `http://localhost:11434` |
| React frontend | `https://your-app.azurestaticapps.net` |
| Backend logs | `/tmp/english-tutor-backend.log` |

---

## Summary — Commands to Run Once

```bash
# Step 1: Install Tailscale
brew install tailscale && sudo tailscale up

# Step 2: Enable Funnel
sudo tailscale funnel 8000

# Step 3: PostgreSQL
brew install postgresql@16 && brew services start postgresql@16
psql postgres -c "CREATE USER etadmin WITH PASSWORD 'pwd'; CREATE DATABASE english_tutor OWNER etadmin;"

# Step 4: Seed database
cd ~/IdeaProjects/english-tutor
DATABASE_URL=postgresql+asyncpg://etadmin:pwd@localhost:5432/english_tutor python scripts/setup_db.py

# Step 5: Update .env
echo "DATABASE_URL=postgresql+asyncpg://etadmin:pwd@localhost:5432/english_tutor" >> .env

# Step 6: Set auto-start (LaunchAgents for backend + caffeinate)
# (copy LaunchAgent plist files from Part 6 above)

# Step 7: Build React with Tailscale URL
cd english-tutor-react
echo "VITE_BACKEND_URL=https://YOUR-MAC.tailXXXX.ts.net" > .env.production
npm run build

# Step 8: Deploy to Azure Static Web Apps
swa deploy dist/ --deployment-token $DEPLOY_TOKEN --env production

# Done!
```
