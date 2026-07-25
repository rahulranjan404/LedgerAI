"""
Speech-to-text service — runs 100% locally using faster-whisper (a
CTranslate2-based re-implementation of OpenAI's Whisper). No API key, no
per-minute cost, no system ffmpeg binary required (audio decoding is handled
internally), and no PyTorch dependency — lighter and faster on CPU than the
original openai-whisper package.

Whisper auto-detects language per segment, which naturally covers English,
Hindi, and code-switched Hinglish audio without any language flag.

Speaker identification: faster-whisper does not provide diarization. For the
MVP the whole transcript is treated as a single stream; true speaker
diarization (e.g. via pyannote.audio) is listed as a nice-to-have in the
README.
"""
import logging
import threading
from pathlib import Path
from typing import Optional

from app.config import settings

logger = logging.getLogger(__name__)

# The model is sizeable and slow to load, so we lazily load once per process
# and reuse it across requests instead of reloading on every transcription call.
_model = None
_model_lock = threading.Lock()


def _get_model():
    global _model
    if _model is None:
        with _model_lock:
            if _model is None:  # re-check inside the lock
                from faster_whisper import WhisperModel  # deferred: heavy import

                logger.info("Loading local Whisper model '%s' (first run downloads it)...", settings.whisper_model_size)
                # compute_type="int8" keeps CPU inference fast and memory-light;
                # switch to "float16" and device="cuda" if you have a supported GPU.
                _model = WhisperModel(settings.whisper_model_size, device="cpu", compute_type="int8")
                logger.info("Whisper model '%s' loaded.", settings.whisper_model_size)
    return _model


def transcribe_audio_file(file_path: str, language: Optional[str] = None) -> str:
    """
    Transcribe an audio/video file to text using a locally-loaded faster-whisper
    model. `language` can be set to "en", "hi", etc. to hint Whisper, or left
    None to let it auto-detect (recommended for mixed Hinglish audio).
    """
    model = _get_model()
    segments, _info = model.transcribe(file_path, language=language)
    return " ".join(segment.text.strip() for segment in segments).strip()


SUPPORTED_AUDIO_EXTENSIONS = {".mp3", ".mp4", ".mpeg", ".mpga", ".m4a", ".wav", ".webm", ".mov"}


def is_audio_or_video(file_path: str) -> bool:
    return Path(file_path).suffix.lower() in SUPPORTED_AUDIO_EXTENSIONS
