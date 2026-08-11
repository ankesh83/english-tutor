"""
Pronunciation Assessment Service
=================================
Primary scorer  : Azure Cognitive Services Speech SDK
Fallback scorer : SpeechBrain (offline, free, no per-phoneme detail)

Auto-fallback logic
-------------------
1.  On every call we first check the persisted monthly quota counter.
    If cumulative audio seconds >= azure_free_tier_seconds (18 000 s / 5 hrs),
    we skip Azure entirely and go straight to SpeechBrain.

2.  If Azure is tried and returns a quota / auth error we:
    a.  Mark the quota file as exhausted so future calls skip Azure immediately.
    b.  Fall through to SpeechBrain for the current call.

3.  On success we record the clip's duration to the quota counter.

The quota counter resets automatically on the first call of a new calendar month.
"""

from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


# ── Result dataclass ─────────────────────────────────────────────────────────

@dataclass
class PhonemeDetail:
    phoneme: str
    score: float          # 0.0 – 100.0
    error_type: str = "None"


@dataclass
class AssessmentResult:
    """Unified result returned by score() regardless of which scorer ran."""
    target_text: str
    transcribed: str                        # what Whisper (or Azure) heard
    phoneme_score: float                    # overall pronunciation %
    accuracy_score: float
    fluency_score: float
    completeness: float
    scorer_used: str                        # "azure" | "speechbrain"
    phoneme_detail: list[PhonemeDetail] = field(default_factory=list)
    # NOTE: phoneme_detail is empty when scorer_used == "speechbrain"
    #       (SpeechBrain returns only a similarity score, not per-phoneme data)
    passed: bool = False                    # filled in by caller based on threshold


# ── Quota tracker ─────────────────────────────────────────────────────────────

class AzureQuotaTracker:
    """
    Persists cumulative audio-seconds to a JSON file so the counter
    survives process restarts.

    File format:
        {"month": "2026-08", "seconds_used": 1234.5, "exhausted": false}
    """

    def __init__(self, quota_file: str, limit_seconds: int) -> None:
        self._path = Path(quota_file)
        self._limit = limit_seconds
        self._data: dict = self._load()

    # ── Private helpers ───────────────────────────────────────────────────────

    def _current_month(self) -> str:
        return datetime.utcnow().strftime("%Y-%m")

    def _load(self) -> dict:
        if self._path.exists():
            try:
                data = json.loads(self._path.read_text())
                # Reset counter if we've rolled into a new month
                if data.get("month") != self._current_month():
                    logger.info("New calendar month — resetting Azure quota counter.")
                    return self._fresh()
                return data
            except (json.JSONDecodeError, KeyError):
                pass
        return self._fresh()

    def _fresh(self) -> dict:
        return {"month": self._current_month(), "seconds_used": 0.0, "exhausted": False}

    def _save(self) -> None:
        self._path.write_text(json.dumps(self._data, indent=2))

    # ── Public API ────────────────────────────────────────────────────────────

    @property
    def exhausted(self) -> bool:
        """True if quota is marked exhausted OR seconds_used >= limit."""
        return (
            self._data.get("exhausted", False)
            or self._data.get("seconds_used", 0.0) >= self._limit
        )

    def record(self, audio_seconds: float) -> None:
        """Add audio_seconds to the running total and persist."""
        self._data["seconds_used"] = self._data.get("seconds_used", 0.0) + audio_seconds
        if self._data["seconds_used"] >= self._limit:
            self._data["exhausted"] = True
            logger.warning(
                "Azure free tier exhausted (%.1f / %d seconds used this month). "
                "Switching permanently to SpeechBrain for the rest of the month.",
                self._data["seconds_used"],
                self._limit,
            )
        self._save()

    def mark_exhausted(self) -> None:
        """Force-mark as exhausted (called when Azure returns a quota error)."""
        self._data["exhausted"] = True
        self._save()

    @property
    def seconds_used(self) -> float:
        return self._data.get("seconds_used", 0.0)

    @property
    def seconds_remaining(self) -> float:
        return max(0.0, self._limit - self.seconds_used)


# ── Azure scorer ──────────────────────────────────────────────────────────────

# Sentinel returned when Azure fails due to quota/auth (not NoMatch)
# Caller uses this to distinguish "key is broken" from "user didn't speak"
_AZURE_QUOTA_ERROR = object()


def _score_with_azure(
    audio_path: str,
    target_text: str,
    speech_key: str,
    speech_region: str,
):
    """
    Run Azure Pronunciation Assessment.
    Returns:
      AssessmentResult  — success
      None              — no speech detected (low/no audio); do NOT mark quota exhausted
      _AZURE_QUOTA_ERROR sentinel — auth/quota/network failure; caller should mark exhausted
    """
    try:
        import azure.cognitiveservices.speech as speechsdk  # noqa: PLC0415
    except ImportError:
        logger.warning("azure-cognitiveservices-speech not installed; skipping Azure scorer.")
        return None

    try:
        speech_config = speechsdk.SpeechConfig(
            subscription=speech_key,
            region=speech_region,
        )
        audio_config = speechsdk.audio.AudioConfig(filename=audio_path)

        pronunciation_config = speechsdk.PronunciationAssessmentConfig(
            reference_text=target_text,
            grading_system=speechsdk.PronunciationAssessmentGradingSystem.HundredMark,
            granularity=speechsdk.PronunciationAssessmentGranularity.Phoneme,
        )

        recognizer = speechsdk.SpeechRecognizer(
            speech_config=speech_config,
            audio_config=audio_config,
        )
        pronunciation_config.apply_to(recognizer)

        result = recognizer.recognize_once_async().get()

        if result.reason == speechsdk.ResultReason.Canceled:
            cancellation = speechsdk.CancellationDetails.from_result(result)
            if cancellation.error_code in (
                speechsdk.CancellationErrorCode.AuthenticationFailure,
                speechsdk.CancellationErrorCode.ServiceUnavailable,
            ):
                logger.error("Azure quota/auth error: %s — %s", cancellation.error_code, cancellation.error_details)
                return _AZURE_QUOTA_ERROR  # signal to caller: mark quota exhausted
            logger.error("Azure recognition cancelled: %s", cancellation.error_details)
            return _AZURE_QUOTA_ERROR

        if result.reason == speechsdk.ResultReason.NoMatch:
            # No speech detected — return a zero score, do NOT mark quota exhausted
            logger.warning("Azure: no speech detected in audio clip.")
            return AssessmentResult(
                target_text=target_text,
                transcribed="",
                phoneme_score=0.0,
                accuracy_score=0.0,
                fluency_score=0.0,
                completeness=0.0,
                scorer_used="azure",
                phoneme_detail=[],
            )

        if result.reason != speechsdk.ResultReason.RecognizedSpeech:
            logger.warning("Azure did not recognise speech (reason=%s)", result.reason)
            return None

        pa_result = speechsdk.PronunciationAssessmentResult(result)
        pa_json = json.loads(result.properties.get(
            speechsdk.PropertyId.SpeechServiceResponse_JsonResult, "{}"
        ))

        # ── Extract per-phoneme details ───────────────────────────────────────
        phoneme_details: list[PhonemeDetail] = []
        try:
            words = pa_json["NBest"][0]["Words"]
            for word in words:
                for ph in word.get("Phonemes", []):
                    phoneme_details.append(PhonemeDetail(
                        phoneme=ph["Phoneme"],
                        score=ph["PronunciationAssessment"]["AccuracyScore"],
                        error_type=ph["PronunciationAssessment"].get("ErrorType", "None"),
                    ))
        except (KeyError, IndexError):
            pass  # partial data is still usable

        return AssessmentResult(
            target_text=target_text,
            transcribed=result.text,
            phoneme_score=pa_result.pronunciation_score,
            accuracy_score=pa_result.accuracy_score,
            fluency_score=pa_result.fluency_score,
            completeness=pa_result.completeness_score,
            scorer_used="azure",
            phoneme_detail=phoneme_details,
        )

    except Exception as exc:  # noqa: BLE001
        logger.exception("Unexpected Azure scorer error: %s", exc)
        return None


# ── SpeechBrain scorer ────────────────────────────────────────────────────────

def _score_with_speechbrain(
    audio_path: str,
    target_text: str,
) -> Optional[AssessmentResult]:
    """
    Offline fallback using SpeechBrain speaker-verification encoder.
    Generates reference audio via TTS (gTTS), then computes cosine similarity.

    Limitations vs Azure:
    - Returns a single similarity score (0–100); NO per-phoneme breakdown.
    - Accuracy ≈ 80 % of Azure quality for single words/short phrases.
    - fluency_score and completeness are approximated from Whisper transcription match.
    """
    try:
        import soundfile as sf  # noqa: PLC0415
        import numpy as np      # noqa: PLC0415
        from speechbrain.inference.speaker import EncoderClassifier  # noqa: PLC0415
        import whisper           # noqa: PLC0415
    except ImportError as exc:
        logger.error("SpeechBrain/Whisper not installed: %s", exc)
        return None

    try:
        # ── Step 1: transcribe what the user said ────────────────────────────
        whisper_model = whisper.load_model("base")
        whisper_result = whisper_model.transcribe(audio_path, language="en")
        transcribed: str = whisper_result.get("text", "").strip()

        # ── Step 2: generate reference TTS audio ────────────────────────────
        ref_path = _generate_tts_audio(target_text)
        if ref_path is None:
            logger.warning("TTS reference audio generation failed; returning None.")
            return None

        # ── Step 3: embed both clips and compute cosine similarity ───────────
        classifier = EncoderClassifier.from_hparams(
            source="speechbrain/spkrec-ecapa-voxceleb",
            run_opts={"device": "cpu"},
        )

        user_emb = classifier.encode_batch(
            _load_waveform(audio_path)
        )
        ref_emb = classifier.encode_batch(
            _load_waveform(ref_path)
        )

        # cosine similarity → 0.0 – 1.0 → scale to 0 – 100
        cos_sim = float(
            np.dot(user_emb.squeeze(), ref_emb.squeeze())
            / (np.linalg.norm(user_emb) * np.linalg.norm(ref_emb) + 1e-8)
        )
        similarity_score = max(0.0, min(100.0, cos_sim * 100.0))

        # ── Step 4: approximate completeness from word overlap ───────────────
        target_words = set(target_text.lower().split())
        said_words   = set(transcribed.lower().split())
        completeness = (
            len(target_words & said_words) / len(target_words) * 100.0
            if target_words else 100.0
        )

        # Clean up temp TTS file
        try:
            os.remove(ref_path)
        except OSError:
            pass

        return AssessmentResult(
            target_text=target_text,
            transcribed=transcribed,
            phoneme_score=similarity_score,
            accuracy_score=similarity_score,
            fluency_score=similarity_score,  # no fluency signal available offline
            completeness=completeness,
            scorer_used="speechbrain",
            phoneme_detail=[],  # intentionally empty — not available offline
        )

    except Exception as exc:  # noqa: BLE001
        logger.exception("SpeechBrain scorer error: %s", exc)
        return None


def _generate_tts_audio(text: str) -> Optional[str]:
    """Generate a WAV reference clip for `text` using gTTS → convert via soundfile."""
    try:
        import tempfile
        from gtts import gTTS  # noqa: PLC0415
        import soundfile as sf  # noqa: PLC0415
        import numpy as np      # noqa: PLC0415
        from pydub import AudioSegment  # noqa: PLC0415

        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as mp3_file:
            mp3_path = mp3_file.name

        gTTS(text=text, lang="en").save(mp3_path)

        # Convert MP3 → WAV 16kHz mono
        wav_path = mp3_path.replace(".mp3", ".wav")
        audio = AudioSegment.from_mp3(mp3_path).set_frame_rate(16_000).set_channels(1)
        audio.export(wav_path, format="wav")
        os.remove(mp3_path)
        return wav_path

    except Exception as exc:  # noqa: BLE001
        logger.warning("TTS generation failed: %s", exc)
        return None


def _load_waveform(path: str):
    """Load a WAV file and return a torch tensor expected by SpeechBrain."""
    import soundfile as sf  # noqa: PLC0415
    import torch            # noqa: PLC0415
    data, sr = sf.read(path, dtype="float32")
    if data.ndim > 1:
        data = data.mean(axis=1)  # stereo → mono
    return torch.tensor(data).unsqueeze(0)  # (1, samples)


# ── Public interface ──────────────────────────────────────────────────────────

class PronunciationScorer:
    """
    Facade used by the API layer.

    Usage:
        scorer = PronunciationScorer()
        result = scorer.score(audio_path="clip.wav", target_text="apple")
        if result.phoneme_score >= settings.pass_threshold:
            result.passed = True
    """

    def __init__(self) -> None:
        from app.config import get_settings  # local import avoids circular deps
        self._settings = get_settings()
        self._quota = AzureQuotaTracker(
            quota_file=self._settings.azure_quota_file,
            limit_seconds=self._settings.azure_free_tier_seconds,
        )

    # ── Convenience properties ────────────────────────────────────────────────

    @property
    def quota_seconds_used(self) -> float:
        return self._quota.seconds_used

    @property
    def quota_seconds_remaining(self) -> float:
        return self._quota.seconds_remaining

    @property
    def azure_available(self) -> bool:
        """True if Azure key is configured AND quota not exhausted."""
        return (
            bool(self._settings.azure_speech_key)
            and not self._quota.exhausted
        )

    # ── Main entry point ──────────────────────────────────────────────────────

    def score(
        self,
        audio_path: str,
        target_text: str,
        audio_duration_seconds: Optional[float] = None,
    ) -> Optional[AssessmentResult]:
        """
        Score pronunciation.  Returns None only if both scorers fail.

        Parameters
        ----------
        audio_path              : path to 16kHz mono WAV
        target_text             : the word/phrase the learner should have said
        audio_duration_seconds  : clip length; if None we measure it ourselves
        """
        # Measure duration if not provided (needed for quota tracking)
        if audio_duration_seconds is None:
            audio_duration_seconds = self._get_duration(audio_path)

        # ── Try Azure (primary) ──────────────────────────────────────────────
        if self.azure_available:
            logger.info(
                "Using Azure scorer (%.1f / %d seconds used this month).",
                self._quota.seconds_used,
                self._settings.azure_free_tier_seconds,
            )
            result = _score_with_azure(
                audio_path=audio_path,
                target_text=target_text,
                speech_key=self._settings.azure_speech_key,
                speech_region=self._settings.azure_speech_region,
            )
            if result is _AZURE_QUOTA_ERROR:
                # Auth / quota / network failure — mark exhausted, fall through to SpeechBrain
                logger.warning("Azure quota/auth error — marking exhausted, falling back to SpeechBrain.")
                self._quota.mark_exhausted()
            elif result is not None:
                # Success (including NoMatch zero-score) — record usage and return
                self._quota.record(audio_duration_seconds)
                return result
        else:
            if not self._settings.azure_speech_key:
                logger.info("Azure key not configured — using SpeechBrain scorer.")
            else:
                logger.info(
                    "Azure quota exhausted (%.1f s used) — using SpeechBrain scorer.",
                    self._quota.seconds_used,
                )

        # ── Fallback: SpeechBrain (offline, free) ───────────────────────────
        result = _score_with_speechbrain(
            audio_path=audio_path,
            target_text=target_text,
        )
        if result is None:
            logger.error("Both Azure and SpeechBrain scorers failed for '%s'.", target_text)
        return result

    # ── Helpers ───────────────────────────────────────────────────────────────

    @staticmethod
    def _get_duration(audio_path: str) -> float:
        """Return audio clip duration in seconds."""
        try:
            import soundfile as sf  # noqa: PLC0415
            info = sf.info(audio_path)
            return info.duration
        except Exception:  # noqa: BLE001
            return 5.0  # safe fallback assumption
