# Phase 1 Issues Log — English Tutor App

**Version:** 0.1.0
**Phase:** Phase 1 — Starter Kit
**Total Issues:** 9

This document logs all issues encountered during Phase 1 development, the root cause of each, and the fix applied or pending. Issues are tracked so future contributors can avoid re-hitting the same problems.

---

## Summary Table

| # | Title | Status | Severity |
|---|-------|--------|----------|
| 1 | `uvicorn` ModuleNotFoundError for `app` | Fixed | High |
| 2 | `.env` not found in `backend/` cwd | Fixed | High |
| 3 | `.azure_quota.json` wrong path | Fixed | Medium |
| 4 | Azure `NoMatch` marks quota exhausted | Fixed | High |
| 5 | `ffmpeg` not installed | Fixed | Medium |
| 6 | `streamlit-webrtc` removed — use `st.audio_input()` | Fixed | High |
| 7 | `pip` timeout on Walmart corporate proxy | Fixed | Medium |
| 8 | SpeechBrain deprecated import path | Pending | Medium |
| 9 | `pyaudioop` missing in Python 3.14 | Pending | High |

---

## Issue Details

---

### Issue 1 — `uvicorn` ModuleNotFoundError for `app`

**Status:** Fixed

**Description:**
Running `uvicorn app.main:app --reload` from the project root directory raised a `ModuleNotFoundError` because Python could not resolve the `app` module. The `app` package lives inside `backend/app/`, so the Python module path only resolves when the working directory is `backend/`.

**Error Message:**
```
ModuleNotFoundError: No module named 'app'
```

**Fix Applied:**
Always start uvicorn from the `backend/` directory, or specify the full dotted path from the project root using `--app-dir`:

```bash
# Option A: cd into backend/ first (recommended for Phase 1)
cd backend
uvicorn app.main:app --reload --port 8000

# Option B: from project root, set the app directory explicitly
uvicorn app.main:app --reload --port 8000 --app-dir backend
```

The `README.md` and `docs/SETUP.md` have been updated to use Option A.

---

### Issue 2 — `.env` not found in `backend/` cwd

**Status:** Fixed

**Description:**
When `uvicorn` was launched from `backend/`, pydantic-settings tried to resolve `.env` relative to the current working directory (`backend/`). The `.env` file lives in the project root (one level up), so `pydantic-settings` silently loaded no values — all keys (including `AZURE_SPEECH_KEY`) came back as empty strings.

**Error Message:**
No exception was raised. Symptoms: `settings.azure_speech_key == ""` even after setting the key in `.env`.

**Fix Applied:**
Compute the `.env` path as an absolute path from the file's own location using `pathlib`, independent of cwd:

```python
# backend/app/config.py
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
_ENV_FILE = _PROJECT_ROOT / ".env"

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(_ENV_FILE), extra="ignore")
```

`Path(__file__).resolve()` is always the absolute path to `config.py` regardless of the working directory, so `_PROJECT_ROOT` resolves correctly whether uvicorn is run from `backend/`, the project root, or anywhere else.

---

### Issue 3 — `.azure_quota.json` wrong path

**Status:** Fixed

**Description:**
The Azure quota tracker writes cumulative audio-seconds to `.azure_quota.json`. When the path was specified as a relative string (`".azure_quota.json"`), the file was created in whatever directory the process was running from. Running from `backend/` created `backend/.azure_quota.json`; running tests from the project root created `/.azure_quota.json` at the root. The quota counter was therefore not shared between runs and always started fresh.

**Error Message:**
No exception. Symptom: quota counter was reset on every restart because the JSON file was written to a different path than the one read on startup.

**Fix Applied:**
Compute the quota file path as an absolute path anchored at `_PROJECT_ROOT` in `config.py`:

```python
# backend/app/config.py
azure_quota_file: str = str(_PROJECT_ROOT / ".azure_quota.json")
```

This means the quota file always resolves to `/path/to/english-tutor/.azure_quota.json` regardless of cwd. The `AzureQuotaTracker` in `backend/app/services/assessment/__init__.py` converts this string to a `Path` object and uses it directly.

---

### Issue 4 — Azure `NoMatch` marks quota exhausted

**Status:** Fixed

**Description:**
When the learner submitted audio that contained no speech (e.g. clicked the mic but stayed silent, or submitted a near-empty WAV), Azure returned `ResultReason.NoMatch`. The original code treated any non-`RecognizedSpeech` result as a quota/auth error and called `quota.mark_exhausted()`. This incorrectly marked the Azure free tier as exhausted after a single silent recording, forcing all subsequent calls to use the offline SpeechBrain fallback for the rest of the calendar month.

**Error Message:**
No exception. Symptom: after one silent clip submission, all subsequent clips scored via SpeechBrain (`scorer_used == "speechbrain"`) even with quota headroom remaining.

**Fix Applied:**
Introduce a sentinel object `_AZURE_QUOTA_ERROR` to distinguish between two failure modes:

```python
# backend/app/services/assessment/__init__.py

# Sentinel returned when Azure fails due to quota/auth (not NoMatch)
_AZURE_QUOTA_ERROR = object()

def _score_with_azure(...):
    ...
    if result.reason == speechsdk.ResultReason.Canceled:
        # Real error (auth, network, quota) → signal exhaustion
        return _AZURE_QUOTA_ERROR

    if result.reason == speechsdk.ResultReason.NoMatch:
        # User said nothing — return zero score; do NOT mark exhausted
        return AssessmentResult(
            phoneme_score=0.0, accuracy_score=0.0, fluency_score=0.0,
            completeness=0.0, scorer_used="azure", ...
        )
```

The `PronunciationScorer.score()` method checks:

```python
if result is _AZURE_QUOTA_ERROR:
    self._quota.mark_exhausted()   # only for real errors
elif result is not None:
    self._quota.record(duration)   # success path (includes NoMatch zero-score)
```

This ensures silent clips consume quota seconds (correctly: Azure still processed the request) but do not permanently disable the Azure scorer.

---

### Issue 5 — `ffmpeg` not installed

**Status:** Fixed

**Description:**
The `pydub` library (used in the SpeechBrain fallback to convert gTTS MP3 output to 16kHz mono WAV) requires `ffmpeg` to be present at the OS level. On a fresh macOS developer machine without Homebrew-installed `ffmpeg`, `pydub` raises an `OSError` when attempting the MP3-to-WAV conversion.

**Error Message:**
```
FileNotFoundError: [Errno 2] No such file or directory: 'ffmpeg'
```
or:
```
pydub.exceptions.CouldntDecodeError: Decoding failed. ffmpeg returned error code: 1
```

**Fix Applied:**
Install `ffmpeg` via Homebrew on macOS. This is now documented in `docs/SETUP.md` as a required OS dependency alongside `espeak-ng`:

```bash
# macOS
brew install ffmpeg espeak-ng

# Ubuntu/Debian
sudo apt-get install ffmpeg espeak-ng
```

`ffmpeg` is only required for the SpeechBrain offline fallback path (specifically the MP3→WAV TTS reference conversion). If Azure is configured and quota is not exhausted, `ffmpeg` is never called.

---

### Issue 6 — `streamlit-webrtc` removed; use `st.audio_input()`

**Status:** Fixed

**Description:**
The original design planned to use the `streamlit-webrtc` third-party package for in-browser microphone capture. This package has a fragile dependency chain (requires `aiortc`, `av`, and `libopus`/`libvpx` at the OS level) and had several open bugs in the versions compatible with Python 3.12+. Additionally, it introduced a WebRTC signalling server requirement that complicated local development.

**Error Message:**
```
ModuleNotFoundError: No module named 'streamlit_webrtc'
```
or during install:
```
ERROR: Could not build wheels for av, which is required to install pyproject.toml-based projects
```

**Fix Applied:**
Remove `streamlit-webrtc` entirely and use `st.audio_input()`, which became available as a built-in widget in Streamlit 1.36.0. This requires zero additional dependencies and works in all browsers that support `getUserMedia`.

```python
# frontend/pages/_03_practice.py
audio_bytes = st.audio_input("Tap to speak")
if audio_bytes:
    # audio_bytes is a BytesIO-like object containing WAV data
    response = requests.post(
        f"{BACKEND_URL}/pronunciation/assess",
        files={"audio": ("recording.wav", audio_bytes, "audio/wav")},
        data={"target_text": target_word, "level": current_level},
    )
```

**Minimum Streamlit version:** 1.36.0 (pinned in `backend/requirements.txt` as `streamlit>=1.36.0`).

---

### Issue 7 — `pip` timeout on Walmart corporate proxy

**Status:** Fixed

**Description:**
On Walmart corporate network (including VPN-connected machines), `pip install` requests to `pypi.org` timed out because the corporate proxy blocked or throttled outbound HTTPS to external package repositories. This caused `pip` to hang or fail with a connection timeout, particularly for large packages like `torch`, `speechbrain`, and `azure-cognitiveservices-speech`.

**Error Message:**
```
WARNING: Retrying (Retry(total=4, ...)) after connection broken by
'ConnectTimeoutError(<pip._vendor.urllib3.connection.HTTPSConnection object>, ...)':
/simple/torch/
```
or simply:
```
ERROR: Could not install packages due to an OSError: [Errno 110] Connection timed out
```

**Fix Applied:**
Install all Python packages while off the corporate VPN (on personal network or WiFi). Once installed, the `.venv` works normally on VPN. No code changes were required.

If VPN is mandatory (e.g. CI/CD environment), configure pip to use an internal Artifactory/Nexus proxy:

```bash
pip install --index-url https://your-internal-pypi-mirror/simple/ -r requirements.txt
```

Document in onboarding: **always run initial `pip install` off VPN** unless an internal PyPI mirror is configured.

---

### Issue 8 — SpeechBrain deprecated import path

**Status:** Pending

**Description:**
SpeechBrain changed its module layout between versions 0.5.x and 1.0.x. The class `EncoderClassifier` moved from `speechbrain.pretrained` to `speechbrain.inference.speaker`. Existing code that uses the old path raises an `ImportError` at runtime.

**Error Message:**
```
ImportError: cannot import name 'EncoderClassifier' from 'speechbrain.pretrained'
```

**Fix Applied (partial):**
The updated import path is already in use in `backend/app/services/assessment/__init__.py`:

```python
from speechbrain.inference.speaker import EncoderClassifier
```

**Remaining work:**
The fix needs to be validated end-to-end once the SpeechBrain offline path is fully exercised in Phase 2 testing. The `speechbrain` package version is not yet pinned in `requirements.txt`; it should be pinned to `speechbrain>=1.0.0` to guarantee the `speechbrain.inference.speaker` path is available.

```
# requirements.txt — add:
speechbrain>=1.0.0
```

---

### Issue 9 — `pyaudioop` missing in Python 3.14

**Status:** Pending

**Description:**
`pyaudioop` (a C extension module for raw audio operations) was removed from the Python standard library in Python 3.14. Several audio processing packages in the dependency chain — notably older versions of `pydub` and `audioop-lts` — attempted to import `pyaudioop` at startup, causing an `ImportError`.

**Error Message:**
```
ModuleNotFoundError: No module named 'pyaudioop'
```

**Root Cause:**
The project was initially developed with Python 3.14 (the default on the developer machine). Python 3.14 removed several deprecated standard-library modules including `pyaudioop`, `audioop`, `sunau`, and `cgi`.

**Fix Applied:**
Recreate the virtual environment using Python 3.12, which still includes `pyaudioop`:

```bash
# Remove the Python 3.14 venv
rm -rf .venv

# Create a new venv with Python 3.12
python3.12 -m venv .venv
source .venv/bin/activate

# Reinstall dependencies
pip install -r backend/requirements.txt
```

**Remaining work:**
Pin the Python version requirement in `pyproject.toml` or `README.md`:

```
Requires-Python: >=3.10,<3.14
```

Also evaluate replacing `pydub` with `soundfile`+`librosa` for the MP3→WAV conversion to eliminate the `pyaudioop` dependency entirely — `soundfile` does not depend on any removed stdlib modules and works on Python 3.14+.

---

## Notes for Future Phases

- Issues 8 and 9 will block the SpeechBrain offline fallback path from running end-to-end. They must be resolved before Phase 2 testing of the offline scorer.
- The Python version constraint (`<3.14`) should be added to CI/CD checks to prevent developers from accidentally using incompatible Python versions.
- If `pydub` is replaced with `soundfile`+`librosa`, Issues 5 (ffmpeg) and 9 (pyaudioop) may both be resolved simultaneously, since `soundfile` reads WAV/FLAC/OGG without system-level `ffmpeg`.
