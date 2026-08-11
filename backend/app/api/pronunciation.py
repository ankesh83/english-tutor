"""
POST /pronunciation/assess
Accepts a WAV file + target text, runs through PronunciationScorer,
returns a unified JSON result to the frontend.

Optional form fields ``user_id`` and ``session_id`` trigger LLM feedback
generation and persistence via CurriculumEngine.
"""

from __future__ import annotations

import logging
import os
import tempfile
from typing import Optional

from fastapi import APIRouter, Depends, Form, HTTPException, Query, UploadFile, File
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db.session import get_db
from app.services.assessment import AssessmentResult, PronunciationScorer

logger = logging.getLogger(__name__)

router = APIRouter()
_scorer: PronunciationScorer | None = None


def _get_scorer() -> PronunciationScorer:
    global _scorer
    if _scorer is None:
        _scorer = PronunciationScorer()
    return _scorer


# ── Response model ────────────────────────────────────────────────────────────

class PhonemeItem(BaseModel):
    phoneme: str
    score: float
    error_type: str = "None"


class AssessResponse(BaseModel):
    target_text: str
    transcribed: str
    phoneme_score: float
    accuracy_score: float
    fluency_score: float
    completeness: float
    scorer_used: str
    phoneme_detail: list[PhonemeItem] = []
    feedback_text: str = ""
    passed: bool
    # quota info so frontend can show a warning when Azure is close to exhausted
    azure_seconds_remaining: float | None = None


# ── Endpoint ──────────────────────────────────────────────────────────────────

@router.post("/assess", response_model=AssessResponse)
async def assess_pronunciation(
    audio: UploadFile = File(..., description="16kHz mono WAV recording"),
    target_text: str = Form(..., description="The word/phrase the learner should have said"),
    level: int = Form(1, description="Curriculum level (1–8)"),
    user_id: Optional[int] = Form(None, description="Authenticated user ID (optional)"),
    session_id: Optional[int] = Form(None, description="Learning session ID (optional)"),
    db: AsyncSession = Depends(get_db),
):
    """
    Score pronunciation of an audio clip against a target text.

    Returns per-phoneme detail when Azure is the scorer; returns only an
    overall similarity score when SpeechBrain is the offline fallback.
    """
    settings = get_settings()

    if not audio.filename:
        raise HTTPException(status_code=400, detail="No audio file provided.")

    # ── Save upload to temp WAV ───────────────────────────────────────────────
    suffix = ".wav"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        content = await audio.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        scorer = _get_scorer()
        result: AssessmentResult | None = scorer.score(
            audio_path=tmp_path,
            target_text=target_text,
        )

        if result is None:
            raise HTTPException(
                status_code=503,
                detail=(
                    "Pronunciation scoring is unavailable. "
                    "Ensure Azure Speech key is configured or SpeechBrain is installed."
                ),
            )

        # Apply pass threshold
        result.passed = result.phoneme_score >= settings.pass_threshold

        # ── Optional: generate LLM feedback ─────────────────────────────────
        feedback_text = ""
        if user_id is not None:
            try:
                from app.services.llm import FeedbackGenerator  # noqa: PLC0415
                weak_phonemes = [
                    p.phoneme for p in result.phoneme_detail
                    if p.score < 60.0
                ]
                fg = FeedbackGenerator()
                feedback_text = fg.generate(
                    target_text=target_text,
                    score=result.phoneme_score,
                    weak_phonemes=weak_phonemes,
                    level=level,
                )
                result.feedback_text = feedback_text
            except Exception as exc:  # noqa: BLE001
                logger.warning("Feedback generation failed: %s", exc)

        # ── Optional: persist result via CurriculumEngine ────────────────────
        if user_id is not None:
            try:
                from app.services.curriculum import CurriculumEngine  # noqa: PLC0415
                engine = CurriculumEngine(db)
                await engine.record_attempt(
                    user_id=user_id,
                    session_id=session_id,
                    level=level,
                    target_text=target_text,
                    result=result,
                )
            except Exception as exc:  # noqa: BLE001
                logger.warning("Failed to record attempt in DB: %s", exc)

        return AssessResponse(
            target_text=result.target_text,
            transcribed=result.transcribed,
            phoneme_score=round(result.phoneme_score, 1),
            accuracy_score=round(result.accuracy_score, 1),
            fluency_score=round(result.fluency_score, 1),
            completeness=round(result.completeness, 1),
            scorer_used=result.scorer_used,
            phoneme_detail=[
                PhonemeItem(
                    phoneme=p.phoneme,
                    score=round(p.score, 1),
                    error_type=p.error_type,
                )
                for p in result.phoneme_detail
            ],
            feedback_text=getattr(result, "feedback_text", "") or feedback_text,
            passed=result.passed,
            azure_seconds_remaining=(
                round(scorer.quota_seconds_remaining, 0)
                if scorer.azure_available else None
            ),
        )

    finally:
        # Always clean up temp file
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


# ── TTS endpoint ──────────────────────────────────────────────────────────────

_tts_cache: dict[str, bytes] = {}   # simple in-memory cache


@router.get("/tts", summary="Text-to-speech — returns WAV audio for a word or sentence")
async def text_to_speech(
    text: str = Query(..., description="Text to synthesise"),
    lang: str = Query("en-US", description="BCP-47 language tag"),
):
    """
    Synthesise speech using Azure TTS and return a WAV audio file.
    Falls back to gTTS (Google, requires internet) if Azure key is not configured.
    Response is cached per (text, lang) to avoid repeat API calls.
    """
    cache_key = f"{lang}::{text}"
    if cache_key in _tts_cache:
        return Response(content=_tts_cache[cache_key], media_type="audio/wav")

    settings = get_settings()

    # ── Try Azure TTS first ───────────────────────────────────────────────────
    if settings.azure_speech_key:
        try:
            import azure.cognitiveservices.speech as speechsdk  # noqa: PLC0415
            import tempfile, os as _os  # noqa: PLC0415

            speech_config = speechsdk.SpeechConfig(
                subscription=settings.azure_speech_key,
                region=settings.azure_speech_region,
            )
            speech_config.speech_synthesis_language = lang
            speech_config.speech_synthesis_voice_name = "en-US-AriaNeural"
            speech_config.set_speech_synthesis_output_format(
                speechsdk.SpeechSynthesisOutputFormat.Riff16Khz16BitMonoPcm
            )

            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                tmp_path = f.name

            audio_cfg = speechsdk.audio.AudioOutputConfig(filename=tmp_path)
            synth = speechsdk.SpeechSynthesizer(
                speech_config=speech_config,
                audio_config=audio_cfg,
            )
            result = synth.speak_text_async(text).get()

            if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
                audio_bytes = open(tmp_path, "rb").read()
                _os.unlink(tmp_path)
                _tts_cache[cache_key] = audio_bytes
                return Response(content=audio_bytes, media_type="audio/wav")
            _os.unlink(tmp_path)
        except Exception:
            pass  # fall through to gTTS

    # ── Fallback: gTTS ────────────────────────────────────────────────────────
    try:
        from gtts import gTTS       # noqa: PLC0415
        from pydub import AudioSegment  # noqa: PLC0415
        import tempfile, io, os as _os  # noqa: PLC0415

        tts = gTTS(text=text, lang=lang[:2])
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
            mp3_path = f.name
        tts.save(mp3_path)

        wav_io = io.BytesIO()
        AudioSegment.from_mp3(mp3_path).set_frame_rate(16000).set_channels(1).export(
            wav_io, format="wav"
        )
        _os.unlink(mp3_path)
        audio_bytes = wav_io.getvalue()
        _tts_cache[cache_key] = audio_bytes
        return Response(content=audio_bytes, media_type="audio/wav")
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"TTS unavailable: {e}")
