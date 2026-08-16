# English Tutor — React Web App

React + TypeScript + Vite frontend. Connects to the FastAPI backend.

## Quick Start (off VPN)

```bash
cd english-tutor-react

# Install dependencies (requires internet / off VPN)
npm install

# Copy env file
cp .env.example .env

# Start backend first (separate terminal)
cd ../backend && uvicorn app.main:app --reload --port 8000

# Start React app
npm run dev
# → http://localhost:3000
```

Vite proxies all `/auth`, `/users`, `/pronunciation` etc. calls to `localhost:8000` automatically.

## React Native Migration

This codebase is designed for easy React Native migration:

| File | Web | React Native |
|---|---|---|
| `src/api/client.ts` | ✅ No change | ✅ No change |
| `src/hooks/useAuth.ts` | localStorage | expo-secure-store |
| `src/hooks/useAudio.ts` | Web Audio API | expo-av |
| `src/context/` | ✅ No change | ✅ No change |
| `src/components/` | `<div>/<button>` | `<View>/<TouchableOpacity>` |
| `src/screens/` | react-router | react-navigation |

Only ~5 files need changes for React Native. All business logic, API calls, and state management reuse identically.

## Build for Production

```bash
npm run build
# Output: dist/ folder — deploy to Azure Static Web Apps
```

## Azure Deployment

```bash
# Install Azure Static Web Apps CLI
npm install -g @azure/static-web-apps-cli

# Build and deploy
npm run build
swa deploy dist/ --env production
```

Set `VITE_BACKEND_URL=https://your-backend.azurecontainerapps.io` in Azure environment variables.
