"""Centralized API client for English Tutor backend."""

import os
import requests
from typing import Optional

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")
TIMEOUT = 30


def _headers(token: str = None) -> dict:
    h = {"Content-Type": "application/json"}
    if token:
        h["Authorization"] = f"Bearer {token}"
    return h


def _safe_detail(resp, fallback: str) -> str:
    """Extract error detail from response, never crash on bad JSON."""
    try:
        return resp.json().get("detail", fallback)
    except Exception:
        return fallback


def login(username: str, password: str) -> tuple[dict | None, str]:
    """POST /auth/login. Returns (result_dict, error_message).
    Backend uses OAuth2PasswordRequestForm → must send as form-urlencoded, not JSON."""
    try:
        resp = requests.post(
            f"{BACKEND_URL}/auth/login",
            data={"username": username, "password": password},  # form-urlencoded
            timeout=TIMEOUT,
        )
        if resp.status_code == 200:
            return resp.json(), ""
        return None, _safe_detail(resp, "Wrong username or password.")
    except requests.exceptions.ConnectionError:
        return None, "Cannot reach the server. Is the backend running?"
    except Exception as e:
        return None, str(e)


def register(
    username: str,
    display_name: str,
    password: str,
    avatar: str = "bear",
    native_lang: str = "hi",
) -> tuple[dict | None, str]:
    """POST /auth/register. Returns (result_dict, error_message)."""
    try:
        resp = requests.post(
            f"{BACKEND_URL}/auth/register",
            json={
                "username": username,
                "display_name": display_name,
                "password": password,
                "avatar": avatar,
                "native_lang": native_lang,
            },
            timeout=TIMEOUT,
        )
        if resp.status_code in (200, 201):
            return resp.json(), ""
        return None, _safe_detail(resp, "Registration failed. Please try again.")
    except requests.exceptions.ConnectionError:
        return None, "Cannot reach the server. Is the backend running?"
    except Exception as e:
        return None, str(e)


def get_progress(user_id: int, token: str) -> list | None:
    """GET /users/{user_id}/progress. Returns list of level progress dicts."""
    try:
        resp = requests.get(
            f"{BACKEND_URL}/users/{user_id}/progress",
            headers=_headers(token),
            timeout=TIMEOUT,
        )
        if resp.status_code == 200:
            return resp.json()
        return None
    except Exception:
        return None


def get_stats(user_id: int, token: str) -> dict | None:
    """GET /users/{user_id}/stats. Returns {total_xp, streak_days, total_attempts}."""
    try:
        resp = requests.get(
            f"{BACKEND_URL}/users/{user_id}/stats",
            headers=_headers(token),
            timeout=TIMEOUT,
        )
        if resp.status_code == 200:
            return resp.json()
        return None
    except Exception:
        return None


def get_recent_results(user_id: int, token: str, limit: int = 5) -> list | None:
    """GET /users/{user_id}/results?limit=N."""
    try:
        resp = requests.get(
            f"{BACKEND_URL}/users/{user_id}/results",
            headers=_headers(token),
            params={"limit": limit},
            timeout=TIMEOUT,
        )
        if resp.status_code == 200:
            return resp.json()
        return None
    except Exception:
        return None


def create_session(user_id: int, token: str, level: int) -> int | None:
    """POST /users/{user_id}/sessions. Returns session_id or None."""
    try:
        resp = requests.post(
            f"{BACKEND_URL}/users/{user_id}/sessions",
            headers=_headers(token),
            json={"level": level},
            timeout=TIMEOUT,
        )
        if resp.status_code in (200, 201):
            data = resp.json()
            return data.get("session_id") or data.get("id")
        return None
    except Exception:
        return None


def end_session(user_id: int, token: str, session_id: int) -> bool:
    """PUT /users/{user_id}/sessions/{session_id}/end."""
    try:
        resp = requests.put(
            f"{BACKEND_URL}/users/{user_id}/sessions/{session_id}/end",
            headers=_headers(token),
            timeout=TIMEOUT,
        )
        return resp.status_code == 200
    except Exception:
        return False


def assess_pronunciation(
    audio_bytes: bytes,
    target_text: str,
    level: int,
    user_id: int = None,
    session_id: int = None,
    token: str = None,
) -> dict | None:
    """POST /pronunciation/assess. Returns score dict or None.

    The endpoint accepts: audio (file), target_text (form), level (form).
    user_id and session_id are recorded on the caller side; the backend
    endpoint does not currently accept them.
    """
    try:
        headers = {}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        resp = requests.post(
            f"{BACKEND_URL}/pronunciation/assess",
            files={"audio": ("recording.wav", audio_bytes, "audio/wav")},
            data={"target_text": target_text, "level": level},
            headers=headers,
            timeout=TIMEOUT,
        )
        if resp.status_code == 200:
            return resp.json()
        return None
    except Exception:
        return None
