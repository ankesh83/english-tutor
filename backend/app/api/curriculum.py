"""Curriculum endpoints.

GET  /curriculum/level/{level}                     — items for a level
GET  /curriculum/level/{level}/status/{user_id}    — per-item completion status
POST /curriculum/unlock-check/{user_id}/{level}    — check and run unlock logic
GET  /curriculum/stories                           — full stories with sentences (Level 5)
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.db.models import CurriculumItem, PracticeResult, User
from app.db.session import get_db
from app.services.curriculum import CurriculumEngine

logger = logging.getLogger(__name__)
router = APIRouter()

# Resolve data dir: /app/data in Docker (mounted volume), or ../../../data locally
_DATA_DIR = (
    Path("/app/data")
    if Path("/app/data").exists()
    else Path(__file__).resolve().parent.parent.parent.parent / "data"
)


# ── Response models ───────────────────────────────────────────────────────────

class CurriculumItemOut(BaseModel):
    id: int
    level: int
    order_index: int
    item_type: str
    text: str
    ipa: str
    hindi_hint: str
    difficulty: int
    tags: list[str] = []
    age_min: int = 6
    age_max: int = 16

    class Config:
        from_attributes = True


class ItemStatusOut(BaseModel):
    item_id: int
    text: str
    best_score: float
    attempts: int
    passed: bool


class UnlockCheckResponse(BaseModel):
    unlocked: bool
    avg_score: float
    next_level: Optional[int]


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.get("/level/{level}", response_model=list[CurriculumItemOut])
async def get_level_items(
    level: int,
    age: Optional[int] = Query(None, description="Filter by learner age"),
    db: AsyncSession = Depends(get_db),
) -> list[CurriculumItemOut]:
    """Return all curriculum items for a given level. Public — no auth required."""
    """Return all curriculum items for a given level, ordered by order_index."""
    stmt = select(CurriculumItem).where(CurriculumItem.level == level)
    if age is not None:
        stmt = stmt.where(
            CurriculumItem.age_min <= age,
            CurriculumItem.age_max >= age,
        )
    stmt = stmt.order_by(CurriculumItem.order_index)
    items = (await db.execute(stmt)).scalars().all()
    return [
        CurriculumItemOut(
            id=item.id,
            level=item.level,
            order_index=item.order_index,
            item_type=item.item_type,
            text=item.text,
            ipa=item.ipa,
            hindi_hint=item.hindi_hint,
            difficulty=item.difficulty or 1,
            tags=item.tags,
            age_min=item.age_min,
            age_max=item.age_max,
        )
        for item in items
    ]


@router.get("/level/{level}/status/{user_id}", response_model=list[ItemStatusOut])
async def get_level_status(
    level: int,
    user_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ItemStatusOut]:
    """Return per-item completion status for a user in a given level.

    For each CurriculumItem we look up the user's best PracticeResult for
    that target text (matched case-insensitively).
    """
    if current_user.id != user_id:
        raise HTTPException(status_code=403, detail="Forbidden.")

    items_stmt = (
        select(CurriculumItem)
        .where(CurriculumItem.level == level)
        .order_by(CurriculumItem.order_index)
    )
    items = (await db.execute(items_stmt)).scalars().all()
    if not items:
        return []

    # Fetch all practice results for this user / level in one query
    results_stmt = select(PracticeResult).where(
        PracticeResult.user_id == user_id,
        PracticeResult.level == level,
    )
    results = (await db.execute(results_stmt)).scalars().all()

    # Map target_text (lower) → best phoneme_score
    best_by_text: dict[str, float] = {}
    attempts_by_text: dict[str, int] = {}
    for r in results:
        key = (r.target_text or "").lower().strip()
        score = r.phoneme_score or 0.0
        best_by_text[key] = max(best_by_text.get(key, 0.0), score)
        attempts_by_text[key] = attempts_by_text.get(key, 0) + 1

    settings_pass_threshold = 80.0
    try:
        from app.config import get_settings  # noqa: PLC0415
        settings_pass_threshold = float(get_settings().pass_threshold)
    except Exception:  # noqa: BLE001
        pass

    output = []
    for item in items:
        key = item.text.lower().strip()
        best = best_by_text.get(key, 0.0)
        att = attempts_by_text.get(key, 0)
        output.append(
            ItemStatusOut(
                item_id=item.id,
                text=item.text,
                best_score=round(best, 1),
                attempts=att,
                passed=best >= settings_pass_threshold,
            )
        )
    return output


@router.post("/unlock-check/{user_id}/{level}", response_model=UnlockCheckResponse)
async def unlock_check(
    user_id: int,
    level: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UnlockCheckResponse:
    """Check whether the user qualifies to unlock the next level.

    If they qualify, runs the unlock and returns ``unlocked=True``.
    """
    if current_user.id != user_id:
        raise HTTPException(status_code=403, detail="Forbidden.")

    engine = CurriculumEngine(db)
    qualified, avg = await engine.check_level_unlock(user_id, level)

    newly_unlocked = False
    if qualified:
        newly_unlocked = await engine.unlock_next_level(user_id, level)
        await db.commit()

    next_level = level + 1 if level < 8 else None
    return UnlockCheckResponse(
        unlocked=qualified or newly_unlocked,
        avg_score=avg,
        next_level=next_level,
    )


@router.get("/grammar")
async def get_grammar_rules() -> list[dict]:
    """Return grammar rules with word banks from data/grammar_rules.json.

    Used by Level 6 (Grammar Game) — returns interactive sentence-building data.
    Public endpoint — no auth required.
    """
    grammar_file = _DATA_DIR / "grammar_rules.json"
    if not grammar_file.exists():
        return []
    try:
        raw = json.loads(grammar_file.read_text(encoding="utf-8"))
        if isinstance(raw, list):
            return raw
        return raw.get("rules", raw.get("grammar_rules", []))
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed to read grammar_rules.json: %s", exc)
        return []


@router.get("/stories")
async def get_stories() -> list[dict]:
    """Return full stories with sentences from data/stories.json.

    Used by Level 5 (Read Stories) — returns rich story objects with
    per-sentence text, hindi context, and focus words.
    Public endpoint — no auth required.
    """
    stories_file = _DATA_DIR / "stories.json"
    if not stories_file.exists():
        return []
    try:
        raw = json.loads(stories_file.read_text(encoding="utf-8"))
        # File is either a list or {"stories": [...]}
        if isinstance(raw, list):
            return raw
        return raw.get("stories", [])
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed to read stories.json: %s", exc)
        return []
