# Android App Plan — English Tutor

## Context

The English Tutor backend is a FastAPI REST API with JWT auth, stateless JSON responses, and multipart audio upload. The design doc (Phase 3+) already planned React Native as the mobile client. The backend exposes 13 endpoints covering auth, curriculum, pronunciation scoring, TTS, conversation, and user progress — all usable from Android with zero backend changes (except CORS hardening for production).

This plan covers everything needed to build and deploy an Android app connected to this backend.

---

## Overview — What You're Building

```
Android App (React Native / Expo)
         │  HTTPS REST
         ▼
FastAPI Backend (existing, already running)
         │
         ├── Azure Speech (pronunciation scoring + TTS)
         ├── Ollama / OpenAI (LLM feedback)
         └── SQLite / PostgreSQL (progress data)
```

The Streamlit web app and Android app share the **same backend** — no duplication.

---

## Tech Stack Choice

**Recommended: React Native + Expo**

Reasons:
- Design doc explicitly names Expo + `expo-av` (already in docs/DESIGN.md §8.2)
- One codebase → iOS + Android
- Expo handles mic permissions, audio recording, camera natively
- JavaScript/TypeScript — easier than Kotlin if you're not an Android specialist
- No extra backend needed — connects to existing FastAPI

**Alternative: Native Kotlin (Android Studio)**
- More control over audio pipeline
- Harder to maintain
- Use only if you need very low-latency audio or custom DSP

---

## Phase 1 — Backend Production Hardening (Before Mobile)

These are backend-only changes. Must be done before releasing the mobile app.

### Files to Change

**`backend/app/main.py`**
```python
# Replace wildcard CORS with env var:
import os
origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:8501").split(",")
app.add_middleware(CORSMiddleware, allow_origins=origins, ...)
```

**`backend/app/api/pronunciation.py`**
- Add file size validation: reject audio > 10MB (prevent DoS)
- Add `Content-Type` check: only accept `audio/wav`, `audio/mpeg`

**`backend/app/main.py`**
- Add `slowapi` or `fastapi-limiter` rate limiting: 10 req/min on `/auth/*`, 60/min on `/pronunciation/assess`

**`.env` additions for production:**
```
ALLOWED_ORIGINS=https://your-backend-domain.com
DATABASE_URL=postgresql+asyncpg://user:pass@host/english_tutor
```

---

## Phase 2 — React Native App Setup

### Prerequisites
```bash
# Install on your Mac
npm install -g @expo/cli
# Install Android Studio + Android SDK + emulator (or use a physical device)
```

### Project Initialization
```bash
npx create-expo-app english-tutor-mobile --template blank-typescript
cd english-tutor-mobile
```

### Key Dependencies to Install
```bash
npx expo install expo-av              # Microphone recording
npx expo install expo-audio           # Newer Expo audio API
npx expo install expo-secure-store    # Store JWT token securely (not AsyncStorage)
npx expo install @react-navigation/native @react-navigation/stack  # Navigation
npx expo install expo-linear-gradient # Match the web app's gradient UI
npx expo install react-native-vector-icons  # Icons
```

---

## Phase 3 — App Architecture

### Folder Structure
```
english-tutor-mobile/
├── src/
│   ├── api/
│   │   └── client.ts         # All backend API calls (mirrors frontend/api_client.py)
│   ├── screens/
│   │   ├── LoginScreen.tsx
│   │   ├── DashboardScreen.tsx
│   │   ├── PracticeScreen.tsx   # Levels 1-8
│   │   └── StoryScreen.tsx
│   ├── components/
│   │   ├── HearButton.tsx       # TTS button → GET /pronunciation/tts
│   │   ├── ScoreCard.tsx        # Phoneme score display
│   │   ├── MicButton.tsx        # Record → POST /pronunciation/assess
│   │   └── ProgressDots.tsx
│   ├── hooks/
│   │   ├── useAudio.ts          # Recording logic with expo-av
│   │   └── useAuth.ts           # JWT token management
│   └── constants/
│       └── api.ts               # BACKEND_URL = "http://YOUR_IP:8000"
```

### `src/api/client.ts` — Mirror of api_client.py
```typescript
const BACKEND = "http://192.168.x.x:8000";  // your Mac's IP on local network

export async function login(username: string, password: string) {
  const form = new FormData();
  form.append("username", username);
  form.append("password", password);
  const res = await fetch(`${BACKEND}/auth/login`, { method: "POST", body: form });
  return res.ok ? res.json() : null;
}

export async function assessPronunciation(
  audioUri: string, targetText: string, level: number, token: string
) {
  const form = new FormData();
  form.append("audio", { uri: audioUri, name: "recording.wav", type: "audio/wav" } as any);
  form.append("target_text", targetText);
  form.append("level", String(level));
  const res = await fetch(`${BACKEND}/pronunciation/assess`, {
    method: "POST", body: form,
    headers: { Authorization: `Bearer ${token}` }
  });
  return res.ok ? res.json() : null;
}

export async function getTTS(text: string): Promise<string> {
  // Returns a local URI for the audio file
  const res = await fetch(`${BACKEND}/pronunciation/tts?text=${encodeURIComponent(text)}`);
  const blob = await res.blob();
  const fileUri = FileSystem.cacheDirectory + "tts.wav";
  // write blob to file → return URI for expo-av to play
  return fileUri;
}
```

### `src/hooks/useAudio.ts` — Recording at 16kHz
```typescript
import { Audio } from "expo-av";

export function useAudio() {
  const startRecording = async () => {
    await Audio.requestPermissionsAsync();
    await Audio.setAudioModeAsync({ allowsRecordingIOS: true });
    const { recording } = await Audio.Recording.createAsync({
      android: {
        extension: ".wav",
        outputFormat: Audio.AndroidOutputFormat.DEFAULT,
        audioEncoder: Audio.AndroidAudioEncoder.DEFAULT,
        sampleRate: 16000,
        numberOfChannels: 1,
        bitRate: 256000,
      },
      ios: {
        extension: ".wav",
        outputFormat: Audio.IOSOutputFormat.LINEARPCM,
        sampleRate: 16000,
        numberOfChannels: 1,
        bitRate: 256000,
      },
    });
    return recording;
  };
  return { startRecording };
}
```

---

## Phase 4 — Screen-by-Screen Implementation

### LoginScreen
- Text inputs for username + password
- `POST /auth/login` (form-urlencoded)
- Store `access_token` in `expo-secure-store` (encrypted, survives app restarts)
- Register form: `POST /auth/register`

### DashboardScreen
- `GET /users/{id}/progress` → level map
- `GET /users/{id}/stats` → XP + streak
- Level cards with "Start" button → navigate to PracticeScreen with `{level}`
- All levels accessible (no lock gate)

### PracticeScreen (Levels 1-8)

| Level | Data source | Key component |
|---|---|---|
| 1 | `GET /curriculum/level/1` | MicButton + ScoreCard |
| 2 | `GET /curriculum/level/2` | MicButton + ScoreCard |
| 3 | `GET /curriculum/level/3` | Tier tabs + MicButton |
| 4 | `GET /curriculum/level/4` | Sentence card + MicButton |
| 5 | `GET /curriculum/level/5` | Full story scroll + MicButton |
| 6 | `GET /curriculum/level/6` | Drag-and-drop grammar slots |
| 7 | `GET /curriculum/level/7` | Prompt card + MicButton |
| 8 | `GET /curriculum/level/8` | Chat bubbles + MicButton |

### HearButton Component
```typescript
async function playTTS(text: string) {
  const uri = await getTTS(text);           // GET /pronunciation/tts
  const { sound } = await Audio.Sound.createAsync({ uri });
  await sound.playAsync();
}
```

### MicButton Component
```
Press to start → press to stop → POST to /pronunciation/assess
Show spinner → display ScoreCard with phoneme breakdown
```

---

## Phase 5 — Connect to Backend

### Local Development (Mac + Android on same WiFi)
```bash
# Find your Mac's local IP
ipconfig getifaddr en0   # e.g. 192.168.1.100

# In constants/api.ts:
export const BACKEND_URL = "http://192.168.1.100:8000";

# Backend must bind to all interfaces:
cd backend && uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Production (Android users worldwide)
1. Deploy backend to cloud (DigitalOcean / Render / Railway — from ~$5/month)
2. Add HTTPS via Let's Encrypt (`nginx` + `certbot`)
3. Set `BACKEND_URL = "https://api.yourdomain.com"` in the app
4. Update `.env`: `ALLOWED_ORIGINS=https://api.yourdomain.com`

---

## Phase 6 — Build & Deploy APK

### Debug APK (testing on your phone)
```bash
npx expo run:android          # Requires Android Studio + USB device/emulator
# OR (modern approach):
npm install -g eas-cli
eas build --platform android --profile preview   # Downloads installable APK
```

### Production APK / App Bundle
```bash
eas build --platform android --profile production
# Downloads .aab → upload to Google Play Store
```

### Google Play Store (optional)
1. One-time $25 developer fee
2. Create app listing with screenshots + description
3. Upload `.aab` (Android App Bundle)
4. Set content rating: **Children's Education**
5. COPPA compliance: no ads, no tracking, add parental consent flow

---

## Effort Estimate

| Phase | Time |
|---|---|
| Phase 1 — Backend hardening | 1 day |
| Phase 2 — Project setup + deps | 1 day |
| Phase 3 — API client + audio hook | 2 days |
| Phase 4 — All 8 screens | 5–7 days |
| Phase 5 — Local + cloud connection | 1 day |
| Phase 6 — Build + test APK | 1–2 days |
| **Total** | **~2 weeks** |

---

## Risks & Mitigations

| Risk | Mitigation |
|---|---|
| Android audio not 16kHz by default | Force via `expo-av` config (see Phase 3) |
| Azure Speech SDK from mobile IP | Works from any IP — no whitelisting needed |
| Large APK size (~30–50MB) | Hermes engine enabled by default in Expo SDK 47+ |
| CORS errors in production | Fix CORS in Phase 1 before deploying |
| Mic permission on Android 10+ | `expo-av` handles via `requestPermissionsAsync()` |

---

## Quick Verification Checklist

1. `cd english-tutor-mobile && npx expo start` → scan QR with **Expo Go** app on Android
2. Login with existing test account → dashboard shows all 8 levels
3. Level 1: tap "🔊 Hear" → audio plays; tap mic → record → score card appears
4. From Android device: `curl http://YOUR_MAC_IP:8000/health` → `{"status":"ok"}`
5. Build APK: `eas build --platform android --profile preview` → install on phone
