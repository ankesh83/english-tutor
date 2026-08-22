"""
English Tutor API — FastAPI entry point
Phases 2-5: Auth, user progress, curriculum, conversation, pronunciation feedback.
"""

import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="English Tutor API",
    description="Pronunciation-first English learning app for Hindi speakers",
    version="0.2.0",
)

# ── CORS — read allowed origins from environment variable ────────────────────
# Local dev:     ALLOWED_ORIGINS=http://localhost:3000,http://localhost:8501
# Tailscale:     ALLOWED_ORIGINS=https://your-mac.tail1234.ts.net,http://localhost:3000
# Azure deploy:  ALLOWED_ORIGINS=https://your-app.azurestaticapps.net
_raw_origins = os.getenv("ALLOWED_ORIGINS", "*")
_origins = [o.strip() for o in _raw_origins.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Startup: auto-create DB tables ───────────────────────────────────────────
@app.on_event("startup")
async def startup():
    """Create all ORM tables on startup (no-op if they already exist)."""
    from app.db.session import engine  # noqa: PLC0415
    from app.db.models import Base     # noqa: PLC0415
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


# ── Health check ─────────────────────────────────────────────────────────────
@app.get("/health", tags=["System"])
async def health():
    """Simple liveness probe."""
    return {"status": "ok", "version": "0.2.0"}


# ── Routers ───────────────────────────────────────────────────────────────────
from app.api import pronunciation, auth, users, curriculum, conversation  # noqa: E402

app.include_router(pronunciation.router, prefix="/pronunciation", tags=["Pronunciation"])
app.include_router(auth.router,          prefix="/auth",          tags=["Auth"])
app.include_router(users.router,         prefix="/users",         tags=["Users"])
app.include_router(curriculum.router,    prefix="/curriculum",    tags=["Curriculum"])
app.include_router(conversation.router,  prefix="/conversation",  tags=["Conversation"])
