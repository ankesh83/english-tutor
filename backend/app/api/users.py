"""User-scoped endpoints.

GET  /users/{user_id}/progress           — level progress summary
GET  /users/{user_id}/results            — recent practice results
GET  /users/{user_id}/stats              — XP, streak, totals
POST /users/{user_id}/sessions           — start a learning session
PUT  /users/{user_id}/sessions/{sid}/end — end a learning session
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.db.models import LearningSession, PracticeResult, Progress, User
from app.db.session import get_db
from app.services.curriculum import CurriculumEngine

logger = logging.getLogger(__name__)
router = APIRouter()

_MAX_LEVELS = 8


# ── Helpers ───────────────────────────────────────────────────────────────────

def _check_user_access(requesting_user: User, target_user_id: int) -> None:
    """Raise 403 if the authenticated user is not the target user."""
    if requesting_user.id != target_user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only access your own data.",
        )


# ── Response models ───────────────────────────────────────────────────────────

class LevelProgressItem(BaseModel):
    level: int
    unlocked: bool
    best_score: float
    attempts: int
    completed: bool


class PracticeResultItem(BaseModel):
    id: int
    level: int
    target_text: str
    transcribed: Optional[str]
    phoneme_score: Optional[float]
    accuracy_score: Optional[float]
    fluency_score: Optional[float]
    completeness: Optional[float]
    scorer_used: Optional[str]
    feedback_text: Optional[str]
    passed: bool
    created_at: datetime

    class Config:
        from_attributes = True


class UserStats(BaseModel):
    total_xp: int
    streak_days: int
    total_attempts: int
    levels_unlocked: int


class CreateSessionRequest(BaseModel):
    level: int


class CreateSessionResponse(BaseModel):
    session_id: int
    level: int
    started_at: datetime


class EndSessionResponse(BaseModel):
    session_id: int
    score_avg: Optional[float]
    xp_earned: int
    ended_at: datetime


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.get("/{user_id}/progress", response_model=list[LevelProgressItem])
async def get_progress(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[LevelProgressItem]:
    """Return one progress entry per level (all 8 levels)."""
    _check_user_access(current_user, user_id)

    stmt = select(Progress).where(Progress.user_id == user_id)
    rows = (await db.execute(stmt)).scalars().all()

    # Build a map: level → Progress row
    by_level: dict[int, Progress] = {r.level: r for r in rows}

    result = []
    for lvl in range(1, _MAX_LEVELS + 1):
        row = by_level.get(lvl)
        if row:
            best = row.best_score or 0.0
            result.append(
                LevelProgressItem(
                    level=lvl,
                    unlocked=row.unlocked,
                    best_score=round(best, 1),
                    attempts=row.attempts or 0,
                    completed=(best >= 80.0 and (row.attempts or 0) > 0),
                )
            )
        else:
            # Level 1 is always unlocked; others start locked
            result.append(
                LevelProgressItem(
                    level=lvl,
                    unlocked=(lvl == 1),
                    best_score=0.0,
                    attempts=0,
                    completed=False,
                )
            )
    return result


@router.get("/{user_id}/results", response_model=list[PracticeResultItem])
async def get_results(
    user_id: int,
    limit: int = Query(10, ge=1, le=100),
    level: Optional[int] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[PracticeResultItem]:
    """Return recent practice results, optionally filtered by level."""
    _check_user_access(current_user, user_id)

    stmt = select(PracticeResult).where(PracticeResult.user_id == user_id)
    if level is not None:
        stmt = stmt.where(PracticeResult.level == level)
    stmt = stmt.order_by(PracticeResult.created_at.desc()).limit(limit)

    rows = (await db.execute(stmt)).scalars().all()

    settings_pass_threshold = 80.0
    try:
        from app.config import get_settings  # noqa: PLC0415
        settings_pass_threshold = float(get_settings().pass_threshold)
    except Exception:  # noqa: BLE001
        pass

    return [
        PracticeResultItem(
            id=r.id,
            level=r.level,
            target_text=r.target_text,
            transcribed=r.transcribed,
            phoneme_score=round(r.phoneme_score, 1) if r.phoneme_score is not None else None,
            accuracy_score=round(r.accuracy_score, 1) if r.accuracy_score is not None else None,
            fluency_score=round(r.fluency_score, 1) if r.fluency_score is not None else None,
            completeness=round(r.completeness, 1) if r.completeness is not None else None,
            scorer_used=r.scorer_used,
            feedback_text=r.feedback_text,
            passed=(r.phoneme_score or 0.0) >= settings_pass_threshold,
            created_at=r.created_at,
        )
        for r in rows
    ]


@router.get("/{user_id}/stats", response_model=UserStats)
async def get_stats(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserStats:
    """Return aggregate stats: total XP, streak, attempts, levels unlocked."""
    _check_user_access(current_user, user_id)

    # Total XP from all learning sessions
    xp_stmt = select(func.coalesce(func.sum(LearningSession.xp_earned), 0)).where(
        LearningSession.user_id == user_id
    )
    total_xp: int = (await db.execute(xp_stmt)).scalar() or 0

    # Total attempts
    attempts_stmt = select(func.count(PracticeResult.id)).where(
        PracticeResult.user_id == user_id
    )
    total_attempts: int = (await db.execute(attempts_stmt)).scalar() or 0

    # Levels unlocked
    levels_stmt = select(func.count(Progress.id)).where(
        Progress.user_id == user_id,
        Progress.unlocked == True,  # noqa: E712
    )
    levels_unlocked: int = (await db.execute(levels_stmt)).scalar() or 0

    # Streak — delegate to CurriculumEngine
    engine = CurriculumEngine(db)
    streak_days = await engine.get_streak(user_id)

    return UserStats(
        total_xp=int(total_xp),
        streak_days=streak_days,
        total_attempts=int(total_attempts),
        levels_unlocked=int(levels_unlocked),
    )


@router.post("/{user_id}/sessions", response_model=CreateSessionResponse, status_code=201)
async def create_session(
    user_id: int,
    body: CreateSessionRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CreateSessionResponse:
    """Start a new learning session and return its ID."""
    _check_user_access(current_user, user_id)

    session = LearningSession(
        user_id=user_id,
        level=body.level,
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)

    return CreateSessionResponse(
        session_id=session.id,
        level=session.level,
        started_at=session.started_at,
    )


@router.put("/{user_id}/sessions/{session_id}/end", response_model=EndSessionResponse)
async def end_session(
    user_id: int,
    session_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> EndSessionResponse:
    """End a learning session and compute the average pronunciation score."""
    _check_user_access(current_user, user_id)

    stmt = select(LearningSession).where(
        LearningSession.id == session_id,
        LearningSession.user_id == user_id,
    )
    session = (await db.execute(stmt)).scalar_one_or_none()
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found.")

    # Compute score_avg from PracticeResults in this session
    avg_stmt = select(func.avg(PracticeResult.phoneme_score)).where(
        PracticeResult.session_id == session_id
    )
    avg_score: Optional[float] = (await db.execute(avg_stmt)).scalar()

    session.ended_at = datetime.utcnow()
    session.score_avg = round(avg_score, 1) if avg_score is not None else None

    await db.commit()
    await db.refresh(session)

    return EndSessionResponse(
        session_id=session.id,
        score_avg=session.score_avg,
        xp_earned=session.xp_earned or 0,
        ended_at=session.ended_at,
    )
