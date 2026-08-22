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

    # ── Save upload + convert to 16kHz mono WAV (handles webm/mp4/ogg from browsers) ──
    content = await audio.read()

    # Detect format by content type or first bytes
    content_type = audio.content_type or ""
    is_wav = content_type == "audio/wav" or content[:4] == b"RIFF"

    if is_wav:
        # Already WAV — save directly
        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
            tmp.write(content)
            tmp_path = tmp.name
    else:
        # Browser sent WebM/OGG/MP4 — convert via ffmpeg to 16kHz mono WAV
        import subprocess  # noqa: PLC0415
        ext = ".webm" if "webm" in content_type else ".ogg" if "ogg" in content_type else ".audio"
        with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as raw_tmp:
            raw_tmp.write(content)
            raw_path = raw_tmp.name

        wav_path = raw_path + ".wav"
        try:
            subprocess.run(
                ["ffmpeg", "-y", "-i", raw_path,
                 "-ar", "16000", "-ac", "1", "-f", "wav", wav_path],
                check=True, capture_output=True,
            )
            tmp_path = wav_path
        except subprocess.CalledProcessError as e:
            os.unlink(raw_path)
            raise HTTPException(status_code=400, detail=f"Audio conversion failed: {e.stderr.decode()[:200]}")
        finally:
            try:
                os.unlink(raw_path)
            except OSError:
                pass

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


# ── Whisper-only transcription (Level 7: child speaks own answer) ─────────────

class TranscribeResponse(BaseModel):
    transcribed: str


@router.post("/transcribe", response_model=TranscribeResponse)
async def transcribe_audio(
    audio: UploadFile = File(..., description="Audio file (any format)"),
):
    """Transcribe audio using Whisper — no pronunciation scoring.

    Used by Level 7 (Speak & Write) to get what the child actually said
    as their own answer, which is different from the question target text.
    """
    content = await audio.read()
    content_type = audio.content_type or ""
    is_wav = content_type == "audio/wav" or content[:4] == b"RIFF"

    if is_wav:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
            tmp.write(content)
            tmp_path = tmp.name
    else:
        import subprocess  # noqa: PLC0415
        ext = ".webm" if "webm" in content_type else ".audio"
        with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as raw_tmp:
            raw_tmp.write(content)
            raw_path = raw_tmp.name
        wav_path = raw_path + ".wav"
        try:
            subprocess.run(
                ["ffmpeg", "-y", "-i", raw_path, "-ar", "16000", "-ac", "1", "-f", "wav", wav_path],
                check=True, capture_output=True,
            )
            tmp_path = wav_path
        except subprocess.CalledProcessError:
            os.unlink(raw_path)
            return TranscribeResponse(transcribed="")
        finally:
            try:
                os.unlink(raw_path)
            except OSError:
                pass

    try:
        import whisper  # noqa: PLC0415
        settings = get_settings()
        model = whisper.load_model(settings.whisper_model)
        result = model.transcribe(tmp_path, language="en")
        return TranscribeResponse(transcribed=result.get("text", "").strip())
    except Exception as exc:  # noqa: BLE001
        logger.warning("Whisper transcription failed: %s", exc)
        return TranscribeResponse(transcribed="")
    finally:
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
    mode: str = Query("normal", description="normal | slow | syllable"),
):
    """
    Synthesise speech using Azure TTS and return a WAV audio file.
    Falls back to gTTS (Google, requires internet) if Azure key is not configured.
    Response is cached per (lang, mode, text) to avoid repeat API calls.

    mode values:
    - normal: standard playback speed
    - slow: 40% slower, for careful listening
    - syllable: 35% slower, for single syllable playback
    """
    cache_key = f"{lang}::{mode}::{text}"
    if cache_key in _tts_cache:
        return Response(content=_tts_cache[cache_key], media_type="audio/wav")

    settings = get_settings()

    # Determine SSML prosody rate based on mode
    if mode == "slow":
        rate = "-40%"
    elif mode == "syllable":
        rate = "-35%"
    else:  # normal
        rate = "+0%"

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

            # Build SSML with rate
            ssml = f"""<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='{lang}'>
  <voice name='en-US-AriaNeural'>
    <prosody rate='{rate}'>{text}</prosody>
  </voice>
</speak>"""
            result = synth.speak_ssml_async(ssml).get()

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
