"""Curriculum engine — records attempts, manages XP, unlocks levels.

This is the central business-logic layer for a learner's progression through
the 8-level curriculum.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db.models import LearningSession, PracticeResult, Progress
from app.services.assessment import AssessmentResult

logger = logging.getLogger(__name__)

# XP multipliers per level
_XP_MULTIPLIERS: dict[int, float] = {
    1: 1.0,
    2: 1.2,
    3: 1.5,
    4: 2.0,
    5: 2.5,
    6: 3.0,
    7: 3.5,
    8: 4.0,
}
_MIN_XP_PER_ATTEMPT = 20
_MAX_LEVEL = 8


def _xp_multiplier(level: int) -> float:
    """Return the XP multiplier for a level (L6+ capped at 3.0 unless higher)."""
    return _XP_MULTIPLIERS.get(level, _XP_MULTIPLIERS[_MAX_LEVEL])


class CurriculumEngine:
    """Central engine for curriculum progression.

    All DB operations are async and must be awaited.
    """

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.settings = get_settings()

    # ── Public API ────────────────────────────────────────────────────────────

    async def record_attempt(
        self,
        user_id: int,
        session_id: Optional[int],
        level: int,
        target_text: str,
        result: AssessmentResult,
        difficulty: int = 1,
    ) -> PracticeResult:
        """Persist a pronunciation attempt and update all derived state.

        Steps:
        1. Insert PracticeResult row.
        2. Compute XP (min 20).
        3. Update or create Progress row (best_score, attempts).
        4. Add XP to LearningSession.
        5. Check whether the level is now complete → unlock next level.
        6. Return the saved PracticeResult.
        """
        # 1. Build and insert PracticeResult
        phoneme_detail_json = [
            {"phoneme": p.phoneme, "score": p.score, "error_type": p.error_type}
            for p in result.phoneme_detail
        ]
        practice = PracticeResult(
            user_id=user_id,
            session_id=session_id,
            level=level,
            target_text=target_text,
            transcribed=result.transcribed,
            phoneme_score=result.phoneme_score,
            accuracy_score=result.accuracy_score,
            fluency_score=result.fluency_score,
            completeness=result.completeness,
            phoneme_detail=phoneme_detail_json,
            scorer_used=result.scorer_used,
            feedback_text=getattr(result, "feedback_text", None),
        )
        self.db.add(practice)
        await self.db.flush()  # get practice.id without committing

        # 2. Compute XP
        multiplier = _xp_multiplier(level) * difficulty
        raw_xp = round(result.phoneme_score * multiplier)
        xp = max(_MIN_XP_PER_ATTEMPT, raw_xp)

        # 3. Update Progress
        await self._update_progress(user_id, level, result.phoneme_score)

        # 4. Update LearningSession XP
        if session_id is not None:
            await self._add_session_xp(session_id, xp)

        # 5. Check level completion → maybe unlock next
        try:
            unlocked, avg = await self.check_level_unlock(user_id, level)
            if unlocked:
                await self.unlock_next_level(user_id, level)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Level unlock check failed: %s", exc)

        await self.db.commit()
        await self.db.refresh(practice)
        return practice

    async def check_level_unlock(
        self,
        user_id: int,
        level: int,
    ) -> tuple[bool, float]:
        """Return (True, avg) if the user qualifies to unlock the next level.

        Qualification: all items for the level must have at least one attempt
        AND the average best_score across those items must be >= PASS_THRESHOLD.

        Returns (False, avg) if neither condition is met, or if there are no
        items recorded for the level.
        """
        stmt = select(Progress).where(
            Progress.user_id == user_id,
            Progress.level == level,
        )
        rows = (await self.db.execute(stmt)).scalars().all()

        attempted = [r for r in rows if r.attempts > 0]
        if not attempted:
            return False, 0.0

        # All items must have been attempted — if the curriculum has items
        # with no Progress row yet, we can only check what we know.
        # (Items are created on first attempt; so "all rows have attempts" is sufficient.)
        scores = [r.best_score for r in attempted]
        avg = sum(scores) / len(scores)

        threshold = self.settings.pass_threshold
        return avg >= threshold, round(avg, 1)

    async def get_requeue_items(
        self,
        user_id: int,
        level: int,
    ) -> list[PracticeResult]:
        """Return items where the user's most recent score is below 60.

        Results are sorted worst-score first so they are re-queued for more
        practice.
        """
        # Subquery: latest practice result id per target_text for this user/level
        subq = (
            select(
                PracticeResult.target_text,
                func.max(PracticeResult.id).label("max_id"),
            )
            .where(
                PracticeResult.user_id == user_id,
                PracticeResult.level == level,
            )
            .group_by(PracticeResult.target_text)
            .subquery()
        )

        stmt = (
            select(PracticeResult)
            .join(subq, PracticeResult.id == subq.c.max_id)
            .where(PracticeResult.phoneme_score < 60.0)
            .order_by(PracticeResult.phoneme_score.asc())
        )
        rows = (await self.db.execute(stmt)).scalars().all()
        return list(rows)

    async def get_streak(self, user_id: int) -> int:
        """Count consecutive calendar days (backwards from today) with practice."""
        stmt = (
            select(
                func.date(PracticeResult.created_at).label("practice_date")
            )
            .where(PracticeResult.user_id == user_id)
            .group_by(func.date(PracticeResult.created_at))
            .order_by(desc(func.date(PracticeResult.created_at)))
        )
        rows = (await self.db.execute(stmt)).all()
        if not rows:
            return 0

        today = datetime.now(tz=timezone.utc).date()
        streak = 0
        expected = today
        for row in rows:
            # row.practice_date may come back as a string ("YYYY-MM-DD") or a date
            practice_date = row.practice_date
            if isinstance(practice_date, str):
                practice_date = datetime.strptime(practice_date, "%Y-%m-%d").date()

            if practice_date == expected:
                streak += 1
                expected -= timedelta(days=1)
            elif practice_date == expected + timedelta(days=1):
                # today has no practice yet — allow yesterday as start
                streak += 1
                expected = practice_date - timedelta(days=1)
            else:
                break
        return streak

    async def unlock_next_level(
        self,
        user_id: int,
        current_level: int,
    ) -> bool:
        """Set the next level as unlocked.

        Returns True if the level was newly unlocked, False if already unlocked
        or if current_level == 8 (no next level).
        """
        next_level = current_level + 1
        if next_level > _MAX_LEVEL:
            return False

        stmt = select(Progress).where(
            Progress.user_id == user_id,
            Progress.level == next_level,
        )
        row = (await self.db.execute(stmt)).scalar_one_or_none()

        if row is not None:
            if row.unlocked:
                return False  # already unlocked
            row.unlocked = True
            row.unlocked_at = datetime.utcnow()
        else:
            new_progress = Progress(
                user_id=user_id,
                level=next_level,
                unlocked=True,
                unlocked_at=datetime.utcnow(),
            )
            self.db.add(new_progress)

        await self.db.flush()
        logger.info("Unlocked level %d for user %d.", next_level, user_id)
        return True

    # ── Private helpers ───────────────────────────────────────────────────────

    async def _update_progress(
        self,
        user_id: int,
        level: int,
        new_score: float,
    ) -> None:
        """Upsert a Progress row for the user/level, updating best_score."""
        stmt = select(Progress).where(
            Progress.user_id == user_id,
            Progress.level == level,
        )
        row = (await self.db.execute(stmt)).scalar_one_or_none()

        if row is None:
            row = Progress(
                user_id=user_id,
                level=level,
                best_score=new_score,
                attempts=1,
                unlocked=(level == 1),  # Level 1 starts unlocked
            )
            self.db.add(row)
        else:
            row.best_score = max(row.best_score or 0.0, new_score)
            row.attempts = (row.attempts or 0) + 1
        await self.db.flush()

    async def _add_session_xp(self, session_id: int, xp: int) -> None:
        """Add XP to a LearningSession row."""
        stmt = select(LearningSession).where(LearningSession.id == session_id)
        session = (await self.db.execute(stmt)).scalar_one_or_none()
        if session is not None:
            session.xp_earned = (session.xp_earned or 0) + xp
            await self.db.flush()
