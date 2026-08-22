"""
SQLAlchemy ORM models — English Tutor database schema
Phase 1: Schema defined, no business logic.
"""

from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, Boolean,
    DateTime, ForeignKey, Text, JSON
)
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


# ── User ─────────────────────────────────────────────────────────────────────
class User(Base):
    """App user (child learner or parent account)."""
    __tablename__ = "users"

    id            = Column(Integer, primary_key=True, index=True)
    username      = Column(String(64), unique=True, nullable=False, index=True)
    display_name  = Column(String(128))           # child's name shown on UI
    password_hash = Column(String(256), nullable=False)
    email         = Column(String(256), unique=True, nullable=True)
    native_lang   = Column(String(32), default="hi")  # ISO 639-1 code (hi = Hindi)
    avatar        = Column(String(64), default="bear") # emoji/avatar slug for child UI
    age           = Column(Integer, nullable=True)  # learner's age 6-16, optional
    is_active     = Column(Boolean, default=True)
    created_at    = Column(DateTime, default=datetime.utcnow)
    updated_at    = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # relationships
    progress      = relationship("Progress",       back_populates="user", cascade="all, delete")
    sessions      = relationship("LearningSession",back_populates="user", cascade="all, delete")
    results       = relationship("PracticeResult", back_populates="user", cascade="all, delete")


# ── Progress ─────────────────────────────────────────────────────────────────
class Progress(Base):
    """Tracks a user's advancement through the 8-level curriculum."""
    __tablename__ = "progress"

    id              = Column(Integer, primary_key=True)
    user_id         = Column(Integer, ForeignKey("users.id"), nullable=False)
    level           = Column(Integer, nullable=False)  # 1–8
    sub_level       = Column(String(32))               # e.g. "alphabet_A", "word_apple"
    attempts        = Column(Integer, default=0)
    best_score      = Column(Float, default=0.0)       # 0.0–100.0
    unlocked        = Column(Boolean, default=False)
    unlocked_at     = Column(DateTime, nullable=True)
    updated_at      = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user            = relationship("User", back_populates="progress")


# ── LearningSession ───────────────────────────────────────────────────────────
class LearningSession(Base):
    """One practice session (e.g. a child sitting down to practise for 10 minutes)."""
    __tablename__ = "learning_sessions"

    id          = Column(Integer, primary_key=True)
    user_id     = Column(Integer, ForeignKey("users.id"), nullable=False)
    level       = Column(Integer, nullable=False)
    started_at  = Column(DateTime, default=datetime.utcnow)
    ended_at    = Column(DateTime, nullable=True)
    score_avg   = Column(Float, nullable=True)   # avg pronunciation % for the session
    xp_earned   = Column(Integer, default=0)     # gamification points

    user         = relationship("User",          back_populates="sessions")
    results      = relationship("PracticeResult",back_populates="session", cascade="all, delete")


# ── PracticeResult ────────────────────────────────────────────────────────────
class PracticeResult(Base):
    """Individual pronunciation attempt for one word/sentence."""
    __tablename__ = "practice_results"

    id              = Column(Integer, primary_key=True)
    user_id         = Column(Integer, ForeignKey("users.id"),            nullable=False)
    session_id      = Column(Integer, ForeignKey("learning_sessions.id"),nullable=True)
    level           = Column(Integer, nullable=False)
    target_text     = Column(String(512), nullable=False)  # what they should say
    transcribed     = Column(String(512))                  # what Whisper heard
    phoneme_score   = Column(Float)                        # 0.0–100.0  (Azure/SpeechBrain)
    accuracy_score  = Column(Float)                        # word-level accuracy
    fluency_score   = Column(Float)                        # cadence / pausing
    completeness    = Column(Float)                        # did they say all words
    phoneme_detail  = Column(JSON)                         # per-phoneme breakdown from Azure
    audio_path      = Column(String(512))                  # path to saved .wav (optional)
    scorer_used     = Column(String(32), default="azure")  # azure | speechbrain | whisper
    feedback_text   = Column(Text)                         # LLM-generated feedback string
    created_at      = Column(DateTime, default=datetime.utcnow)

    user    = relationship("User",            back_populates="results")
    session = relationship("LearningSession", back_populates="results")


# ── Curriculum ────────────────────────────────────────────────────────────────
class CurriculumItem(Base):
    """
    A single learnable item (alphabet, word, sentence, story).
    Loaded from data/*.json at startup; stored here for querying progress.
    """
    __tablename__ = "curriculum_items"

    id              = Column(Integer, primary_key=True)
    level           = Column(Integer, nullable=False)
    order_index     = Column(Integer, nullable=False)
    item_type       = Column(String(32))    # alphabet | word | sentence | story | grammar
    text            = Column(String(1024), nullable=False)
    ipa             = Column(String(256))   # IPA phoneme string for reference
    hindi_hint      = Column(String(512))   # transliteration hint for Hindi speakers
    difficulty      = Column(Integer, default=1)  # 1–5
    age_min         = Column(Integer, default=6)   # minimum recommended age
    age_max         = Column(Integer, default=16)  # maximum recommended age
    tags            = Column(JSON)          # ["animal", "food", "action", …]
    audio_url       = Column(String(512))   # pre-recorded reference audio (future)
