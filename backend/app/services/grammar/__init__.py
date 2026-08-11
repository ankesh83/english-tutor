"""Grammar checking service for Level 6 (SVO sentence building).

The GrammarChecker validates subject-verb-object sentence construction,
scores the exercise, and combines a grammar score with a pronunciation
score for a blended result.
"""

from __future__ import annotations

import logging
import random
from typing import Any

logger = logging.getLogger(__name__)


class GrammarChecker:
    """Validate and score SVO sentence building exercises.

    ``rule`` dicts are expected to have the shape::

        {
          "word_bank": {
            "subjects": ["The cat", "A dog"],
            "verbs": ["runs", "jumps"],
            "objects": ["fast", "high"]
          }
        }
    """

    def __init__(self) -> None:
        # Lazy import to avoid circular dependency at module load time
        from app.services.llm import FeedbackGenerator  # noqa: PLC0415
        self.feedback_gen = FeedbackGenerator()

    # ── Public API ────────────────────────────────────────────────────────────

    def validate_sentence(
        self,
        subject: str,
        verb: str,
        obj: str,
        rule: dict[str, Any],
    ) -> tuple[bool, float, str]:
        """Validate a learner's SVO sentence against a rule's word bank.

        Parameters
        ----------
        subject, verb, obj:
            The words the learner chose for each slot.
        rule:
            A curriculum rule dict containing a ``word_bank`` key.

        Returns
        -------
        (is_valid, score_0_to_100, feedback_message)
        """
        word_bank: dict[str, list[str]] = rule.get("word_bank", {})
        valid_subjects: list[str] = word_bank.get("subjects", [])
        valid_verbs: list[str] = word_bank.get("verbs", [])
        valid_objects: list[str] = word_bank.get("objects", [])

        # All three slots must be filled and come from the allowed word bank
        def _in_bank(value: str, bank: list[str]) -> bool:
            return bool(value and any(v.lower() == value.lower() for v in bank))

        subject_ok = _in_bank(subject, valid_subjects)
        verb_ok = _in_bank(verb, valid_verbs)
        obj_ok = _in_bank(obj, valid_objects)

        is_valid = subject_ok and verb_ok and obj_ok
        score = 100.0 if is_valid else 0.0

        if is_valid:
            feedback = (
                f"Great sentence! '{subject} {verb} {obj}' — that is correct! "
                "Keep building more sentences like this!"
            )
        else:
            missing = []
            if not subject_ok:
                missing.append("subject")
            if not verb_ok:
                missing.append("verb")
            if not obj_ok:
                missing.append("object")
            parts_str = " and ".join(missing) if missing else "some parts"
            feedback = (
                f"Good try! Check your {parts_str} — make sure you pick a word "
                "from the word box. You can do it!"
            )

        return is_valid, score, feedback

    def generate_exercise(self, rule: dict[str, Any]) -> dict[str, str]:
        """Pick random words from the rule's word bank for each SVO slot.

        Returns a dict with ``subject``, ``verb``, ``object``, and
        ``expected_sentence`` keys.
        """
        word_bank: dict[str, list[str]] = rule.get("word_bank", {})

        subjects: list[str] = word_bank.get("subjects", ["The cat"])
        verbs: list[str] = word_bank.get("verbs", ["runs"])
        objects: list[str] = word_bank.get("objects", ["fast"])

        subject = random.choice(subjects)
        verb = random.choice(verbs)
        obj = random.choice(objects)

        return {
            "subject": subject,
            "verb": verb,
            "object": obj,
            "expected_sentence": f"{subject} {verb} {obj}.",
        }

    def score_combined(
        self,
        grammar_score: float,
        pronunciation_score: float,
    ) -> float:
        """Blend grammar and pronunciation scores 50 / 50."""
        return round(grammar_score * 0.5 + pronunciation_score * 0.5, 1)
