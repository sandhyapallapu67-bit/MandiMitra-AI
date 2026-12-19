"""
MandiMitra AI - Voice Assistant Helper (STT & Optional TTS)
-----------------------------------------------------------
Handles speech-to-text transcription and optional text-to-speech playback
entirely server-side so no API keys are ever exposed to browser code.

Speech-to-Text order:
  1. Existing Gemini Interactions API multimodal audio input (supports English & Telugu).
  2. Optional `SpeechRecognition` fallback (if installed in environment).
  3. Manual text input fallback in the UI.

Text-to-Speech:
  - Uses pure-Python `gTTS` (supports English `en` and Telugu `te`) to synthesize
    MP3 audio in memory (`io.BytesIO`). Gracefully reports errors when offline
    or unavailable so the assistant always stays usable.
"""

from __future__ import annotations

import io
import re
from typing import Any, Dict, Optional

from gemini_helper import is_gemini_configured, transcribe_audio_with_gemini

LANG_CONFIG: Dict[str, Dict[str, str]] = {
    "English": {"tts_code": "en", "sr_locale": "en-IN", "display": "English (en-IN)"},
    "Telugu": {"tts_code": "te", "sr_locale": "te-IN", "display": "తెలుగు (te-IN)"},
}

MAX_AUDIO_BYTES = 15 * 1024 * 1024  # 15 MB safety guard for inline audio


def check_voice_capabilities() -> Dict[str, Any]:
    """Inspect available STT and TTS capabilities safely (never exposes keys)."""
    gemini_ok, gemini_msg = is_gemini_configured()

    try:
        import speech_recognition  # noqa: F401
        sr_installed = True
    except Exception:
        sr_installed = False

    try:
        import gtts  # noqa: F401
        gtts_installed = True
    except Exception:
        gtts_installed = False

    if gemini_ok:
        stt_status = "Gemini Multimodal Audio Transcription ready (English & Telugu)"
    elif sr_installed:
        stt_status = "SpeechRecognition fallback ready (requires internet)"
    else:
        stt_status = (
            "Automatic transcription requires a configured GEMINI_API_KEY in .env "
            "(manual text input always works below)."
        )

    return {
        "gemini_stt_ready": gemini_ok,
        "gemini_status_msg": gemini_msg,
        "sr_fallback_installed": sr_installed,
        "tts_ready": gtts_installed,
        "stt_status": stt_status,
    }


def transcribe_audio_bytes(
    audio_bytes: bytes,
    language: str = "English",
    mime_type: str = "audio/wav",
) -> Dict[str, Any]:
    """
    Transcribe recorded microphone audio bytes into text.
    Returns structured dict: {ok, text, source, error}.
    """
    if not audio_bytes:
        return {
            "ok": False,
            "text": "",
            "source": "none",
            "error": "No audio data was captured. Please record again or type your question below.",
        }

    if len(audio_bytes) > MAX_AUDIO_BYTES:
        return {
            "ok": False,
            "text": "",
            "source": "none",
            "error": "Audio recording is too large (limit: 15 MB). Please record a shorter question.",
        }

    # 1. Primary: Existing Gemini Interactions API (supports English & Telugu cleanly)
    gemini_ok, _ = is_gemini_configured()
    gemini_err: Optional[str] = None
    if gemini_ok:
        res = transcribe_audio_with_gemini(
            audio_bytes=audio_bytes,
            mime_type=mime_type,
            language=language,
        )
        if res.get("ok") and res.get("text"):
            return {
                "ok": True,
                "text": res["text"].strip(),
                "source": "gemini_audio",
                "error": None,
            }
        gemini_err = res.get("error")

    # 2. Secondary fallback: SpeechRecognition library if installed
    locale = LANG_CONFIG.get(language, LANG_CONFIG["English"])["sr_locale"]
    try:
        import speech_recognition as sr  # type: ignore

        recognizer = sr.Recognizer()
        with sr.AudioFile(io.BytesIO(audio_bytes)) as source:
            audio_data = recognizer.record(source)
        transcript = recognizer.recognize_google(audio_data, language=locale)
        if transcript and transcript.strip():
            return {
                "ok": True,
                "text": transcript.strip(),
                "source": "speech_recognition",
                "error": None,
            }
    except ImportError:
        pass
    except Exception as exc:
        err_name = type(exc).__name__
        if err_name == "UnknownValueError":
            return {
                "ok": False,
                "text": "",
                "source": "speech_recognition",
                "error": "Could not clearly recognize speech from the recording. Try speaking closer to the mic or use text input.",
            }
        return {
            "ok": False,
            "text": "",
            "source": "speech_recognition",
            "error": gemini_err or f"Speech transcription failed ({err_name}). Please use manual text input below.",
        }

    # Neither backend succeeded
    return {
        "ok": False,
        "text": "",
        "source": "none",
        "error": (
            gemini_err
            or "Speech-to-text is unavailable because GEMINI_API_KEY is not configured in .env. "
               "Please type your question using the manual input box below."
        ),
    }


def _clean_text_for_tts(text: str) -> str:
    """Strip markdown formatting symbols so spoken audio sounds natural."""
    cleaned = re.sub(r"```[\s\S]*?```", " ", text)
    cleaned = re.sub(r"[*_`#>|]", " ", cleaned)
    cleaned = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", cleaned)
    cleaned = cleaned.replace("₹", " rupees ")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    # Keep TTS reasonable length so audio generates quickly
    if len(cleaned) > 1200:
        cleaned = cleaned[:1200] + "..."
    return cleaned


def synthesize_speech_mp3(text: str, language: str = "English") -> Dict[str, Any]:
    """
    Convert response text to MP3 bytes using gTTS (optional voice reply).
    Returns structured dict: {ok, audio_bytes, error}.
    """
    clean_text = _clean_text_for_tts(text or "")
    if not clean_text:
        return {"ok": False, "audio_bytes": None, "error": "No text available to read aloud."}

    try:
        from gtts import gTTS
    except ImportError:
        return {
            "ok": False,
            "audio_bytes": None,
            "error": "Optional text-to-speech package 'gTTS' is not installed. Run: pip install gTTS",
        }

    tts_lang = LANG_CONFIG.get(language, LANG_CONFIG["English"])["tts_code"]
    try:
        buf = io.BytesIO()
        tts = gTTS(text=clean_text, lang=tts_lang, slow=False)
        tts.write_to_fp(buf)
        buf.seek(0)
        return {"ok": True, "audio_bytes": buf.read(), "error": None}
    except Exception as exc:
        return {
            "ok": False,
            "audio_bytes": None,
            "error": f"Could not generate voice audio ({type(exc).__name__}). Check your internet connection.",
        }
