"""Story pause analysis service for Level 5.

Inspects the word-timing data returned by Azure's pronunciation assessment JSON
and compares expected pause positions (commas, sentence ends) against the
actual inter-word gaps recorded in the audio.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class PauseAnalysis:
    """Result of a pause-pattern analysis."""

    pause_score: float                   # 0–100
    missing_pauses: list[str] = field(default_factory=list)
    extra_pauses: list[str] = field(default_factory=list)


class StoryPauseAnalyzer:
    """Analyse pause patterns in a child's story reading.

    Azure returns word-level timing in 100-nanosecond units (``Offset`` /
    ``Duration``).  We convert those to milliseconds and compare gaps between
    consecutive words against configurable thresholds for comma and
    sentence-end pauses.
    """

    COMMA_GAP_MS: int = 200    # minimum gap (ms) expected at a comma
    SENTENCE_GAP_MS: int = 500  # minimum gap (ms) expected at a sentence end

    # ── Public API ────────────────────────────────────────────────────────────

    def analyze_pauses(
        self,
        azure_words: list[dict],
        target_sentences: list[str],
    ) -> PauseAnalysis:
        """Compare timing data against expected pause positions.

        Parameters
        ----------
        azure_words:
            List of ``{word, offset_ms, duration_ms, end_ms}`` dicts as
            returned by :meth:`extract_words_with_timing`.
        target_sentences:
            The sentences the learner was asked to read (in order).
        """
        if not azure_words:
            return PauseAnalysis(pause_score=0.0)

        missing_pauses: list[str] = []
        extra_pauses: list[str] = []

        # Build a flat sequence of (word, gap_after_ms) pairs
        gaps = self._compute_gaps(azure_words)

        # Identify expected pause positions from target_sentences
        expected_comma_positions: set[str] = set()
        expected_sentence_positions: set[str] = set()

        for sentence in target_sentences:
            words = sentence.lower().split()
            for i, w in enumerate(words):
                clean = re.sub(r"[^a-z']", "", w)
                if "," in w and i < len(words) - 1:
                    expected_comma_positions.add(clean)
                if w.endswith((".", "!", "?")) and i == len(words) - 1:
                    expected_sentence_positions.add(clean)

        # Check each gap against expectations
        for word_clean, gap_ms, label in gaps:
            is_comma_pos = word_clean in expected_comma_positions
            is_sent_pos = word_clean in expected_sentence_positions

            if is_sent_pos:
                if gap_ms < self.SENTENCE_GAP_MS:
                    missing_pauses.append(
                        f"No sentence pause after '{word_clean}' (gap={gap_ms:.0f}ms)"
                    )
            elif is_comma_pos:
                if gap_ms < self.COMMA_GAP_MS:
                    missing_pauses.append(
                        f"No comma pause after '{word_clean}' (gap={gap_ms:.0f}ms)"
                    )
            else:
                # Unexpected pause — long gap where none is expected
                threshold = self.SENTENCE_GAP_MS
                if gap_ms >= threshold:
                    extra_pauses.append(
                        f"Unexpected pause after '{word_clean}' (gap={gap_ms:.0f}ms)"
                    )

        # Score: start at 100, deduct per issue
        score = 100.0 - (10.0 * len(missing_pauses)) - (5.0 * len(extra_pauses))
        score = max(0.0, score)

        return PauseAnalysis(
            pause_score=score,
            missing_pauses=missing_pauses,
            extra_pauses=extra_pauses,
        )

    def extract_words_with_timing(self, azure_json: dict) -> list[dict]:
        """Extract per-word timing from an Azure pronunciation assessment JSON.

        Azure stores timing in 100-nanosecond ticks.  We convert to ms.

        Returns a list of::

            {"word": str, "offset_ms": float, "duration_ms": float, "end_ms": float}
        """
        try:
            words_raw: list[dict] = azure_json["NBest"][0]["Words"]
        except (KeyError, IndexError, TypeError):
            logger.warning("azure_json does not contain NBest[0].Words — returning empty list.")
            return []

        result: list[dict] = []
        for w in words_raw:
            offset_ticks = w.get("Offset", 0)
            duration_ticks = w.get("Duration", 0)
            offset_ms = offset_ticks / 10_000
            duration_ms = duration_ticks / 10_000
            result.append(
                {
                    "word": w.get("Word", ""),
                    "offset_ms": offset_ms,
                    "duration_ms": duration_ms,
                    "end_ms": offset_ms + duration_ms,
                }
            )
        return result

    # ── Private helpers ───────────────────────────────────────────────────────

    def _compute_gaps(
        self,
        azure_words: list[dict],
    ) -> list[tuple[str, float, str]]:
        """Return (cleaned_word, gap_ms_after, label) for each word except the last."""
        result = []
        for i in range(len(azure_words) - 1):
            current = azure_words[i]
            nxt = azure_words[i + 1]
            gap_ms = nxt["offset_ms"] - current["end_ms"]
            word_clean = re.sub(r"[^a-z']", "", current["word"].lower())
            result.append((word_clean, max(0.0, gap_ms), f"{i}"))
        return result
