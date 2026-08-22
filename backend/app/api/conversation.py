"""Conversation endpoint for Level 8 (free conversation practice).

POST /conversation/turn  — process one conversational turn
"""

from __future__ import annotations

import json
import logging
import os
import tempfile
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel

from app.config import get_settings

logger = logging.getLogger(__name__)
router = APIRouter()

# Resolve data dir: /app/data in Docker (mounted volume), or project root locally
_DATA_DIR = (
    Path("/app/data")
    if Path("/app/data").exists()
    else Path(__file__).resolve().parent.parent.parent.parent / "data"
)
_SCENARIOS_FILE = _DATA_DIR / "conversation_scenarios.json"

# Default Tara persona used when no scenario is found
_DEFAULT_PERSONA = (
    "You are Tara, a friendly English teacher for children aged 5-14 "
    "learning English in India. The student's first language is Hindi. "
    "Keep responses short (1-3 sentences), warm, and at a Grade 2 reading level."
)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _load_scenario(scenario_id: str) -> dict:
    """Load a scenario dict from conversation_scenarios.json.

    Returns a default scenario if the file is missing or the ID is not found.
    """
    if _SCENARIOS_FILE.exists():
        try:
            data = json.loads(_SCENARIOS_FILE.read_text(encoding="utf-8"))
            scenarios: list[dict] = data.get("scenarios", data if isinstance(data, list) else [])
            for s in scenarios:
                if str(s.get("id", "")) == str(scenario_id):
                    return s
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to load scenarios file: %s", exc)

    # Default fallback scenario
    return {
        "id": scenario_id,
        "title": "General Conversation",
        "persona": _DEFAULT_PERSONA,
        "context": "Have a friendly, simple conversation with the child in English.",
    }


def _transcribe_audio(audio_path: str) -> str:
    """Transcribe audio using Whisper.  Returns empty string on failure."""
    try:
        import whisper  # noqa: PLC0415

        settings = get_settings()
        model = whisper.load_model(settings.whisper_model)
        result = model.transcribe(audio_path, language="en")
        return result.get("text", "").strip()
    except ImportError:
        logger.warning("whisper not installed; cannot transcribe audio.")
        return ""
    except Exception as exc:  # noqa: BLE001
        logger.warning("Whisper transcription failed: %s", exc)
        return ""


def _score_audio(audio_path: str, target_text: str) -> Optional[float]:
    """Score pronunciation; returns None if scorer unavailable."""
    try:
        from app.services.assessment import PronunciationScorer  # noqa: PLC0415

        scorer = PronunciationScorer()
        result = scorer.score(audio_path=audio_path, target_text=target_text)
        if result is not None:
            return result.phoneme_score
    except Exception as exc:  # noqa: BLE001
        logger.warning("Pronunciation scoring failed: %s", exc)
    return None


def _build_conversation_prompt(
    scenario: dict,
    history: list[dict],
    user_turn: str,
) -> str:
    """Build an engaging conversation prompt for Tara."""
    persona = scenario.get("persona", _DEFAULT_PERSONA)
    context = scenario.get("context", "")
    title   = scenario.get("title", "General Conversation")

    lines = [
        f"You are Tara, a lively and curious English-speaking friend talking to a Hindi-speaking child aged 5–14.",
        f"Scenario: {title}. {context}",
        "",
        f"RULES — follow all of them:",
        f"1. Always react specifically to what the child JUST said — mention their words back.",
        f"2. Keep your reply SHORT (2–3 sentences max).",
        f"3. ALWAYS end with a question to keep the conversation going. Never end without a question.",
        f"4. Be warm, natural, and curious — like a real friend, not a teacher giving a lecture.",
        f"5. If the child gives a short or unclear answer, gently ask them to say more: 'Tell me more!' or 'What do you mean?'",
        f"6. Match their energy — if they're excited, be excited back.",
        f"7. Use simple English (Grade 2 level). One Hindi word occasionally is fine.",
        f"8. Never repeat yourself or say the same question twice.",
        "",
    ]

    for turn in history:
        role    = turn.get("role", "user")
        content = turn.get("content", "")
        if role == "user":
            lines.append(f"Child: {content}")
        else:
            lines.append(f"Tara: {content}")

    lines.append(f"Child: {user_turn}")
    lines.append("Tara (react to what child said, then ask ONE question):")
    return "\n".join(lines)


def _call_llm(prompt: str) -> str:
    """Try Ollama, then OpenAI, then a canned response."""
    settings = get_settings()

    # Try Ollama
    try:
        import httpx  # noqa: PLC0415

        response = httpx.post(
            f"{settings.ollama_base_url}/api/generate",
            json={"model": settings.ollama_model, "prompt": prompt, "stream": False},
            timeout=90,  # llama3.1:8b needs up to 60s for longer prompts
        )
        response.raise_for_status()
        text = response.json().get("response", "").strip()
        if text:
            return text
    except Exception as exc:  # noqa: BLE001
        logger.debug("Ollama conversation call failed: %s", exc)

    # Try OpenAI
    if settings.openai_api_key:
        try:
            import openai  # noqa: PLC0415

            client = openai.OpenAI(api_key=settings.openai_api_key)
            completion = client.chat.completions.create(
                model=settings.openai_model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=100,
                temperature=0.7,
            )
            text = completion.choices[0].message.content.strip()
            if text:
                return text
        except Exception as exc:  # noqa: BLE001
            logger.debug("OpenAI conversation call failed: %s", exc)

    # Canned fallback
    return "That is wonderful! Keep going — you are doing great! What would you like to say next?"


def _get_suggestion(user_text: str) -> str:
    """Return a simple vocabulary / grammar suggestion for the user's turn."""
    if not user_text:
        return "Try to say a full sentence, like 'I like apples.'"
    words = user_text.lower().split()
    if len(words) < 3:
        return "Try to say a longer sentence with a subject and a verb!"
    return "Well done! Keep practising to speak more fluently."


# ── Response model ────────────────────────────────────────────────────────────

class ConversationTurnResponse(BaseModel):
    tara_response: str
    transcribed: str
    pronunciation_score: Optional[float]
    suggestion: str
    turn_number: int


# ── Endpoint ──────────────────────────────────────────────────────────────────

@router.post("/turn", response_model=ConversationTurnResponse)
async def conversation_turn(
    audio: Optional[UploadFile] = File(None),
    text_input: Optional[str] = Form(None),
    scenario_id: str = Form(...),
    turn_number: int = Form(1),
    conversation_history: str = Form("[]"),
    user_id: int = Form(...),
) -> ConversationTurnResponse:
    """Process one conversational turn.

    Either ``audio`` or ``text_input`` must be provided.
    Returns Tara's response, the transcription, and a pronunciation score.
    """
    if audio is None and not text_input:
        raise HTTPException(
            status_code=400,
            detail="Either an audio file or text_input must be provided.",
        )

    # Parse conversation history
    try:
        history: list[dict] = json.loads(conversation_history)
        if not isinstance(history, list):
            history = []
    except (json.JSONDecodeError, TypeError):
        history = []

    transcribed = text_input or ""
    pronunciation_score: Optional[float] = None
    tmp_path: Optional[str] = None

    # 1. Transcribe audio (if provided)
    if audio is not None and audio.filename:
        try:
            suffix = ".wav"
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                content = await audio.read()
                tmp.write(content)
                tmp_path = tmp.name

            if not transcribed:
                transcribed = _transcribe_audio(tmp_path)

            # 2. Score pronunciation against transcribed text (if we got one)
            if transcribed and tmp_path:
                pronunciation_score = _score_audio(tmp_path, transcribed)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Audio processing error: %s", exc)
        finally:
            if tmp_path:
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass

    user_text = transcribed or text_input or ""

    # 3. Load scenario
    scenario = _load_scenario(scenario_id)

    # 4. Build prompt and call LLM
    prompt = _build_conversation_prompt(scenario, history, user_text)
    tara_response = _call_llm(prompt)

    # 5. Generate suggestion
    suggestion = _get_suggestion(user_text)

    return ConversationTurnResponse(
        tara_response=tara_response,
        transcribed=transcribed,
        pronunciation_score=(
            round(pronunciation_score, 1) if pronunciation_score is not None else None
        ),
        suggestion=suggestion,
        turn_number=turn_number,
    )


class FeedbackResponse(BaseModel):
    feedback: str
    llm_available: bool
    content_score: int = 0   # 0–100 content quality score from LLM


@router.post("/feedback", response_model=FeedbackResponse)
async def get_llm_feedback(
    prompt: str = Form(...),
    user_answer: str = Form(...),
    level: int = Form(7),
    overall_score: float = Form(0),
    accuracy_score: float = Form(0),
    fluency_score: float = Form(0),
    completeness: float = Form(0),
    weak_sounds: str = Form("[]"),
    strong_sounds: str = Form("[]"),
) -> FeedbackResponse:
    """Evaluate Level 7 answer on pronunciation, grammar, and content using phoneme data."""
    try:
        weak_list   = json.loads(weak_sounds)
        strong_list = json.loads(strong_sounds)
    except (json.JSONDecodeError, TypeError):
        weak_list, strong_list = [], []

    weak_desc   = ", ".join(f'"{p.get("phoneme","?")}\" ({round(p.get("score",0))}%)' for p in weak_list[:4]) or "none"
    strong_desc = ", ".join(f'"{p.get("phoneme","?")}\"' for p in strong_list[:3]) or "none"

    has_scores = overall_score > 0

    pronunciation_section = ""
    if has_scores:
        pronunciation_section = (
            f"\n--- PRONUNCIATION DATA (from speech analysis) ---\n"
            f"Accuracy: {round(accuracy_score)}%\n"
            f"Fluency: {round(fluency_score)}%\n"
            f"Completeness: {round(completeness)}%\n"
            f"Sounds needing practice: {weak_desc}\n"
            f"Sounds done well: {strong_desc}\n"
            f"--- END PRONUNCIATION DATA ---\n"
        )

    feedback_prompt = (
        f"You are Tara, a friendly and direct English teacher for Hindi-speaking children aged 5–14.\n\n"
        f"=== QUESTION (what was asked) ===\n"
        f"{prompt}\n"
        f"=== CHILD'S ANSWER (what the child actually said) ===\n"
        f"{user_answer}\n"
        f"=== END ===\n"
        f"{pronunciation_section}\n"
        f"Evaluate the child's answer and give feedback in exactly 4 parts:\n\n"
        f"CONTENT_SCORE: [give a number 0-100 for how well the child answered the QUESTION above — "
        f"100 = perfect answer, 50 = partial, 0 = didn't answer at all. "
        f"Base this ONLY on the CHILD'S ANSWER vs the QUESTION. Do NOT confuse them.]\n\n"
        f"📝 CONTENT: Did the CHILD'S ANSWER address the QUESTION? What was good? "
        f"Give one specific grammar correction if needed.\n\n"
        f"🗣️ PRONUNCIATION: {'Name the weakest sound (' + weak_desc + ') and give one simple tip to fix it.' if has_scores else 'Encourage clear, slow speech.'}\n\n"
        f"⭐ ENCOURAGEMENT: One warm sentence. End with शाबाश or बहुत अच्छा.\n\n"
        f"IMPORTANT: Output CONTENT_SCORE first as a plain number on its own line, "
        f"then the 3 feedback sections. Keep total under 7 sentences. Simple English (Grade 2).\n"
        f"Tara:"
    )

    raw_feedback = _call_llm(feedback_prompt)
    llm_available = raw_feedback != "That is wonderful! Keep going — you are doing great! What would you like to say next?"

    # Extract content_score from response
    content_score = 0
    feedback_text = raw_feedback
    import re as _re  # noqa: PLC0415
    score_match = _re.search(r'CONTENT_SCORE[:\s]*(\d{1,3})', raw_feedback, _re.IGNORECASE)
    if score_match:
        content_score = min(100, int(score_match.group(1)))
        # Remove the score line from feedback shown to user
        feedback_text = _re.sub(r'CONTENT_SCORE[:\s]*\d{1,3}\n?', '', raw_feedback).strip()

    return FeedbackResponse(feedback=feedback_text, llm_available=llm_available, content_score=content_score)


class FollowupResponse(BaseModel):
    answer: str


@router.post("/followup", response_model=FollowupResponse)
async def followup_question(
    context: str = Form(...),   # Tara's initial feedback
    question: str = Form(...),  # Child's follow-up question
) -> FollowupResponse:
    """Answer a follow-up question from the child about Tara's feedback.

    Maintains context of what Tara said and gives a focused, child-friendly answer.
    """
    prompt = (
        f"You are Tara, a friendly English teacher for Hindi-speaking children aged 5–14.\n"
        f"You already gave this feedback to the child:\n"
        f"\"{context}\"\n\n"
        f"The child is now asking: \"{question}\"\n\n"
        f"Answer clearly and warmly in 2–3 sentences. Use simple English (Grade 2 level).\n"
        f"If they ask about a specific sound, give a mouth-shape tip or compare to a Hindi sound.\n"
        f"If they ask for an example word, give one they would know.\n"
        f"Tara:"
    )
    answer = _call_llm(prompt)
    return FollowupResponse(answer=answer)


@router.post("/phoneme-feedback", response_model=FeedbackResponse)
async def get_phoneme_feedback(
    target_text: str = Form(...),
    overall_score: float = Form(...),
    accuracy_score: float = Form(0),
    fluency_score: float = Form(0),
    completeness: float = Form(0),
    weak_sounds: str = Form("[]"),   # JSON: [{"phoneme":"æ","score":42,"error_type":"Mispronunciation"}]
    strong_sounds: str = Form("[]"), # JSON: [{"phoneme":"l","score":95}]
    level: int = Form(5),
) -> FeedbackResponse:
    """Convert phoneme analysis data into human-readable Tara feedback using LLM.

    Sends the raw Azure phoneme scores to Ollama/OpenAI and gets back
    warm, child-friendly feedback in simple English (with Hindi hints).
    Used by Level 5 (Read Stories) after a full story reading.
    """
    try:
        weak_list  = json.loads(weak_sounds)
        strong_list = json.loads(strong_sounds)
    except (json.JSONDecodeError, TypeError):
        weak_list, strong_list = [], []

    # Build a clear summary for the LLM
    weak_desc = ", ".join(
        f'"{p.get("phoneme","?")}\" ({round(p.get("score",0))}%)'
        for p in weak_list[:5]
    ) or "none"

    strong_desc = ", ".join(
        f'"{p.get("phoneme","?")}\"'
        for p in strong_list[:4]
    ) or "none"

    level_context = {
        5: "reading a story aloud",
        7: "speaking their answer",
        8: "having a conversation",
    }.get(level, "practising English")

    # Identify the weakest metric to focus feedback on
    metrics = {
        "fluency (how smoothly they read)":         round(fluency_score),
        "completeness (reading all the words)":     round(completeness),
        "accuracy (correct pronunciation)":         round(accuracy_score),
    }
    weakest_metric, weakest_score = min(metrics.items(), key=lambda x: x[1])

    # Fluency tips
    fluency_tip = ""
    if fluency_score < 70:
        fluency_tip = (
            "FLUENCY FOCUS: Their fluency score is low. Give specific tips: "
            "read slower, pause fully at full stops (.), breathe at commas (,), "
            "do not rush or skip words. Mention their fluency score directly."
        )

    completeness_tip = ""
    if completeness < 80:
        completeness_tip = (
            "COMPLETENESS FOCUS: They did not read all the words. "
            "Encourage them to read every word, not skip lines, and not stop early."
        )

    prompt = (
        f"You are Tara, a direct and encouraging English teacher for Hindi-speaking children aged 5–14.\n"
        f"A child just finished {level_context}.\n\n"
        f"The text was: \"{target_text[:200]}{'...' if len(target_text)>200 else ''}\"\n\n"
        f"SCORES:\n"
        f"- Pronunciation accuracy: {round(accuracy_score)}%\n"
        f"- Fluency (smoothness of reading): {round(fluency_score)}%\n"
        f"- Completeness (words read): {round(completeness)}%\n"
        f"- Overall: {round(overall_score)}%\n"
        f"- Weak sounds: {weak_desc}\n"
        f"- Strong sounds: {strong_desc}\n\n"
        f"LOWEST AREA: {weakest_metric} at {weakest_score}% — this MUST be the main focus.\n"
        f"{fluency_tip}\n"
        f"{completeness_tip}\n\n"
        f"Write 4 sentences of feedback:\n"
        f"1. Start by naming the LOWEST score directly — e.g. 'Your fluency was 61% — let me tell you how to improve it!'\n"
        f"2. Explain exactly WHY that score is low and what it means in simple words\n"
        f"3. Give ONE specific, actionable tip to fix it (e.g. for fluency: pause at full stops; for sounds: mouth shape)\n"
        f"4. Mention what they did well, then encourage them to try again\n\n"
        f"Rules: simple English (Grade 2), no IPA symbols, be honest but warm. "
        f"End with one Hindi word of encouragement (e.g. शाबाश, बहुत अच्छा).\n"
        f"Tara:"
    )

    feedback = _call_llm(prompt)
    llm_available = feedback != "That is wonderful! Keep going — you are doing great! What would you like to say next?"

    return FeedbackResponse(feedback=feedback, llm_available=llm_available)
