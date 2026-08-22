"""LLM-based feedback generation.

Tries Ollama (local), then OpenAI, then a deterministic template.
All external calls are lazy-imported so startup never fails.
"""

from __future__ import annotations

import logging
from typing import Optional

from app.config import get_settings

logger = logging.getLogger(__name__)

# Maps Azure IPA phoneme symbol → (English chars, Hindi sound-like, child-friendly tip)
_IPA_TO_CHILD: dict[str, tuple[str, str, str]] = {
    "æ":  ("a",   "ऐ",  'Open mouth wide like a big smile. Say "aa" but shorter'),
    "eɪ": ("a",   "ए",  'Say "ay" — like in Hindi "ए". Not "aa"'),
    "ɪ":  ("i",   "इ",  'Short "i" — say it fast, like in "sit"'),
    "iː": ("ee",  "ई",  'Long "ee" — stretch it! Like Hindi "ई"'),
    "ʌ":  ("u",   "अ",  'Relaxed "uh" — mouth easy, not tight. Like Hindi "अ"'),
    "uː": ("oo",  "ऊ",  'Round lips like a circle and say "oo". Like Hindi "ऊ"'),
    "ɒ":  ("o",   "ऑ",  'Drop your jaw wide open and say "o". Like Hindi "ऑ"'),
    "oʊ": ("o",   "ओ",  'Say "oh" — like Hindi "ओ". Not "aa"'),
    "aɪ": ("i",   "आई", 'Say "aa" then "ee" quickly — "aai". Like Hindi "आई"'),
    "aʊ": ("ou",  "आउ", 'Say "aa" then "oo" quickly — "aau"'),
    "ɔɪ": ("oy",  "ओइ", 'Say "oh" then "ee" quickly — "oi"'),
    "ð":  ("th",  "द",  'Put tongue gently between teeth and hum. Soft "th" like in "the"'),
    "θ":  ("th",  "थ",  'Put tongue between teeth and blow air. Hard "th" like in "three"'),
    "v":  ("v",   "व",  'Rest top teeth on lower lip and hum. Not "b"! Top teeth on lip'),
    "w":  ("w",   "व",  'Make round lips first like blowing a kiss, then say "uh"'),
    "ŋ":  ("ng",  "ङ",  'Close back of mouth like in "sing". Tongue touches back of throat'),
    "ʃ":  ("sh",  "श",  'Tell someone to be quiet — shhhh! Like Hindi "श"'),
    "ʒ":  ("s",   "ज़",  'Like "sh" but with voice — "zhh". Like "measure"'),
    "dʒ": ("j",   "ज",  'Tongue touches roof of mouth, then "j". Like Hindi "ज"'),
    "tʃ": ("ch",  "च",  'Like Hindi "च" — tongue on roof, then breathe out'),
    "r":  ("r",   "र",  'Curl tongue back — do NOT roll it like Hindi "र". Keep it still'),
    "f":  ("f",   "फ",  'Upper teeth on lower lip, blow air out. Not "ph"!'),
    "z":  ("z",   "ज़",  'Like a bee buzzing — zzzzz! Like Hindi "ज़"'),
    "l":  ("l",   "ल",  'Touch tongue tip to roof of mouth just behind teeth. Like Hindi "ल"'),
    "n":  ("n",   "न",  'Touch tongue to roof of mouth and hum. Like Hindi "न"'),
    "m":  ("m",   "म",  'Close lips completely and hum. Like Hindi "म"'),
    "p":  ("p",   "प",  'Close lips, build up air, pop them open. Like Hindi "प"'),
    "b":  ("b",   "ब",  'Close lips and say "b" with voice. Like Hindi "ब"'),
    "t":  ("t",   "ट",  'Tap tongue on roof of mouth quickly. Lighter than Hindi "ट"'),
    "d":  ("d",   "ड",  'Like "t" but with voice. Lighter than Hindi "ड"'),
    "k":  ("k",   "क",  'Back of tongue touches back of mouth. Like Hindi "क"'),
    "g":  ("g",   "ग",  'Like "k" but with voice — from throat. Like Hindi "ग"'),
    "s":  ("s",   "स",  'Show teeth slightly and blow — ssss! Like Hindi "स"'),
    "h":  ("h",   "ह",  'Just breathe out — no extra sound. Like Hindi "ह"'),
    "j":  ("y",   "य",  'Quick "y" before a vowel. Like Hindi "य"'),
}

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

# Phoneme → helpful Hindi-backed hint (keys are IPA, values are child-friendly descriptions)
_PHONEME_HINTS: dict[str, str] = {
    "æ":  'The letter "a" sounds like Hindi "ऐ" — open your mouth wide, like a big smile 😊',
    "eɪ": 'The letter "a" says "ay" here — like Hindi "ए". Not "aa"!',
    "ɪ":  'The letter "i" is SHORT here — say it fast, like a quick "इ"',
    "iː": 'The letters "ee" or "ea" — stretch it long! Like Hindi "ई" लंबा',
    "ʌ":  'The letter "u" here sounds like "अ" — relaxed, mouth easy',
    "uː": 'The letters "oo" — round your lips like a circle 🔵 and say "ऊ"',
    "ɒ":  'The letter "o" — drop jaw wide and say "ऑ"',
    "oʊ": 'The letter "o" says "oh" — like Hindi "ओ". Not "aa"!',
    "ð":  'The letters "th" — put your tongue gently between your teeth and hum softly',
    "θ":  'The letters "th" — tongue between teeth, breathe out (like blowing on hot food 🍲)',
    "v":  'The letter "v" — rest your TOP teeth on your LOWER lip. Not "b"! 🦷',
    "w":  'The letter "w" — make round lips first 💋 then say "uh"',
    "ŋ":  'The letters "ng" — close the back of your mouth. Like in "sing" or "ring" 🎵',
    "ʃ":  'The letters "sh" — tell someone to be quiet: shhhh! 🤫',
    "dʒ": 'The letter "j" — tongue on roof of mouth, then "j". Like Hindi "ज"',
    "tʃ": 'The letters "ch" — like Hindi "च". Tongue on roof then breathe out',
    "r":  'The letter "r" — curl your tongue back. Do NOT roll it like Hindi "र" 🚫',
    "f":  'The letter "f" — upper teeth on lower lip, blow air out 💨',
    "z":  'The letter "z" — like a bee buzzing: zzzzz! 🐝 Like Hindi "ज़"',
    "l":  'The letter "l" — touch tongue tip just behind your top teeth. Like Hindi "ल"',
}


def _build_user_prompt(
    target_text: str,
    score: float,
    weak_phonemes: list[str],
) -> str:
    if weak_phonemes:
        struggles = []
        for ph in weak_phonemes[:3]:  # max 3 to keep prompt short
            mapping = _IPA_TO_CHILD.get(ph)
            if mapping:
                eng_char, hindi_sound, tip = mapping
                struggles.append(f'- The letter(s) "{eng_char}" (sounds like Hindi "{hindi_sound}"): {tip}')
            else:
                struggles.append(f'- The sound "{ph}"')
        struggles_text = "\n".join(struggles)
        return (
            f'The child tried to say "{target_text}" and got {score:.0f}%.\n'
            f"They had difficulty with:\n{struggles_text}\n"
            f"Give 2-3 sentences of warm encouragement and ONE specific tip they can try right now.\n"
            f"Use very simple English and add one Hindi phrase to help."
        )
    else:
        return (
            f'The child said "{target_text}" and got {score:.0f}%.\n'
            f"Give 2-3 sentences of enthusiastic praise in simple English. Add a Hindi encouragement phrase."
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
