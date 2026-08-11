"""LLM-based feedback generation.

Tries Ollama (local), then OpenAI, then a deterministic template.
All external calls are lazy-imported so startup never fails.
"""

from __future__ import annotations

import logging
from typing import Optional

from app.config import get_settings

logger = logging.getLogger(__name__)

TARA_SYSTEM_PROMPT = """You are Tara, a friendly English teacher for children aged 5-14 learning English in India.
The student's first language is Hindi.
Rules:
- Keep feedback to exactly 2-3 sentences
- Be warm, encouraging, never say "wrong"
- Use very simple English (Grade 2 level)
- End with ONE specific actionable tip
- Optionally add ONE Hindi phrase in Devanagari to help
- Do NOT use technical terms like "phoneme" or "fricative"
- If the score is high (>=80), celebrate enthusiastically!"""

# Phoneme → helpful Hindi-backed hint
_PHONEME_HINTS: dict[str, str] = {
    "æ": "Try saying 'ऐ' with your mouth a little more open — like a small smile!",
    "ð": "Touch the tip of your tongue gently between your teeth and blow air softly.",
    "θ": "Put your tongue lightly between your teeth and breathe out — like 'th' in 'the'.",
    "v": "Touch your top teeth to your lower lip and make a buzzing sound — 'व' but with a buzz!",
    "w": "Round your lips like you are about to whistle and say 'व'.",
    "ɪ": "Say a short 'इ' — keep it quick!",
    "ʌ": "Open your mouth a little and say a short 'अ'.",
    "ɒ": "Open your mouth wide and say 'ऑ' like in 'box'.",
    "ʊ": "Say a short 'उ' — keep your lips lightly rounded.",
    "ŋ": "Let the sound ring through your nose, like the 'ं' nasal in Hindi.",
    "r": "Curl your tongue slightly back — do not trill it like in Hindi.",
    "l": "Touch the tip of your tongue to the roof of your mouth just behind your teeth.",
    "z": "Say 'स' but make your throat buzz — like a bee!",
}


def _build_user_prompt(
    target_text: str,
    score: float,
    weak_phonemes: list[str],
) -> str:
    phoneme_str = ", ".join(weak_phonemes) if weak_phonemes else "none identified"
    return (
        f'The child tried to say "{target_text}" and got {score:.0f}%.\n'
        f"Weak phonemes: {phoneme_str}.\n"
        "Generate encouragement and one specific tip."
    )


class FeedbackGenerator:
    """Generate child-friendly feedback for a pronunciation attempt.

    Call order: Ollama → OpenAI → template fallback.
    Results are cached in-memory (keyed on target_text + first weak phoneme)
    to avoid repeated LLM calls for the same word.
    """

    def __init__(self) -> None:
        self.settings = get_settings()
        self._cache: dict[tuple[str, str], str] = {}

    # ── Public API ────────────────────────────────────────────────────────────

    def generate(
        self,
        target_text: str,
        score: float,
        weak_phonemes: list[str],
        level: int = 1,
    ) -> str:
        """Return a 2-3 sentence feedback string for a child learner."""
        cache_key = (
            target_text.lower().strip(),
            weak_phonemes[0] if weak_phonemes else "",
        )
        if cache_key in self._cache:
            return self._cache[cache_key]

        result = (
            self._call_ollama(target_text, score, weak_phonemes)
            or self._call_openai(target_text, score, weak_phonemes)
            or self._template_feedback(score, weak_phonemes, target_text)
        )

        self._cache[cache_key] = result
        return result

    # ── LLM back-ends ─────────────────────────────────────────────────────────

    def _call_ollama(
        self,
        target_text: str,
        score: float,
        weak_phonemes: list[str],
    ) -> Optional[str]:
        """Try the local Ollama server.  Returns None on any error."""
        try:
            import httpx  # noqa: PLC0415
        except ImportError:
            logger.debug("httpx not installed; skipping Ollama.")
            return None

        try:
            url = f"{self.settings.ollama_base_url}/api/generate"
            user_prompt = _build_user_prompt(target_text, score, weak_phonemes)
            payload = {
                "model": self.settings.ollama_model,
                "system": TARA_SYSTEM_PROMPT,
                "prompt": user_prompt,
                "stream": False,
            }
            response = httpx.post(url, json=payload, timeout=20)
            response.raise_for_status()
            data = response.json()
            text = data.get("response", "").strip()
            if text:
                logger.debug("Ollama feedback generated for '%s'.", target_text)
                return text
            return None
        except Exception as exc:  # noqa: BLE001
            logger.debug("Ollama call failed: %s", exc)
            return None

    def _call_openai(
        self,
        target_text: str,
        score: float,
        weak_phonemes: list[str],
    ) -> Optional[str]:
        """Try OpenAI API.  Returns None on any error or missing key."""
        if not self.settings.openai_api_key:
            return None
        try:
            import openai  # noqa: PLC0415
        except ImportError:
            logger.debug("openai not installed; skipping OpenAI feedback.")
            return None

        try:
            client = openai.OpenAI(api_key=self.settings.openai_api_key)
            user_prompt = _build_user_prompt(target_text, score, weak_phonemes)
            completion = client.chat.completions.create(
                model=self.settings.openai_model,
                messages=[
                    {"role": "system", "content": TARA_SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                max_tokens=120,
                temperature=0.7,
            )
            text = completion.choices[0].message.content.strip()
            if text:
                logger.debug("OpenAI feedback generated for '%s'.", target_text)
                return text
            return None
        except Exception as exc:  # noqa: BLE001
            logger.debug("OpenAI call failed: %s", exc)
            return None

    def _template_feedback(
        self,
        score: float,
        weak_phonemes: list[str],
        target_text: str,
    ) -> str:
        """Deterministic fallback — never throws, always returns a useful string."""
        word = target_text.strip().split()[0] if target_text.strip() else "that"

        if score >= 90:
            opener = f"Wow, amazing work! You said '{word}' perfectly! 🎉"
            tip = "Keep practising every day to stay so good!"
        elif score >= 80:
            opener = f"Great job! You said '{word}' really well!"
            tip = "Practise saying it a little slower to make it even better."
        elif score >= 60:
            opener = f"Good try! You are getting better at saying '{word}'."
            tip = "Listen to the example sound once more and try again — you can do it!"
        elif score >= 40:
            opener = f"Nice effort saying '{word}'! Every try makes you better."
            tip = "Take a deep breath, listen carefully to the example, and try once more."
        else:
            opener = f"That is a good start with '{word}'! Let's try together."
            tip = "Listen to the example sound carefully, then copy it slowly."

        # Add a phoneme-specific tip if we have one
        hint = ""
        for ph in weak_phonemes:
            if ph in _PHONEME_HINTS:
                hint = f" {_PHONEME_HINTS[ph]}"
                break

        return f"{opener}{hint} {tip}"
