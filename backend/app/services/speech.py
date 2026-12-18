"""Local speech-to-text with Faster-Whisper. Optional: the interview works fully without it."""
import logging
import tempfile
import threading
from pathlib import Path

from ..config import MAX_AUDIO_MB, WHISPER_MODEL, WHISPER_MODEL_DIR

log = logging.getLogger("speech")
ALLOWED_TYPES = {"audio/webm", "audio/ogg", "audio/wav", "audio/x-wav", "audio/wave", "audio/mpeg", "audio/mp3", "audio/mp4", "audio/m4a", "audio/x-m4a", "audio/aac", "video/webm", "application/ogg"}
EXT = {"webm": ".webm", "ogg": ".ogg", "wav": ".wav", "wave": ".wav", "mpeg": ".mp3", "mp3": ".mp3", "mp4": ".m4a", "m4a": ".m4a", "x-m4a": ".m4a", "aac": ".aac", "x-wav": ".wav"}


class SpeechError(Exception):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


class SpeechService:
    def __init__(self):
        self._model = None
        self._lock = threading.Lock()

    @staticmethod
    def library_available() -> bool:
        try:
            import faster_whisper  # noqa: F401
            return True
        except Exception:
            return False

    @staticmethod
    def model_cached() -> bool:
        d = Path(WHISPER_MODEL_DIR)
        return d.exists() and any(d.iterdir())

    def _load(self):
        with self._lock:
            if self._model is None:
                if not self.library_available():
                    raise SpeechError("Speech recognition is not installed on the server. Type your answer instead (or run: pip install faster-whisper).", 503)
                from faster_whisper import WhisperModel
                try:
                    self._model = WhisperModel(WHISPER_MODEL, device="cpu", compute_type="int8", download_root=WHISPER_MODEL_DIR)
                except Exception as e:
                    log.warning("Whisper model load failed: %s", e)
                    raise SpeechError("The local speech model is not available. Run `python scripts/download_whisper_model.py` once while online, or type your answer.", 503)
        return self._model

    def transcribe(self, data: bytes, content_type: str, filename: str = "") -> dict:
        if not data:
            raise SpeechError("The recording is empty. Hold the microphone button and speak, then try again.")
        if len(data) > MAX_AUDIO_MB * 1024 * 1024:
            raise SpeechError(f"Recording is too large (max {MAX_AUDIO_MB} MB). Keep answers under about 3 minutes.", 413)
        ctype = (content_type or "").split(";")[0].strip().lower()
        if ctype not in ALLOWED_TYPES:
            raise SpeechError(f"Unsupported audio format '{ctype or 'unknown'}'. Use WebM, OGG, WAV, MP3 or M4A.", 415)
        suffix = EXT.get(ctype.split("/")[-1], Path(filename).suffix or ".webm")
        model = self._load()
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=True) as tmp:
            tmp.write(data); tmp.flush()
            try:
                segments, info = model.transcribe(tmp.name, beam_size=1, vad_filter=True, language="en")
                text = " ".join(s.text.strip() for s in segments).strip()
            except Exception as e:
                log.warning("Transcription failed: %s", e)
                raise SpeechError("The audio could not be decoded. Try recording again or type your answer.", 422)
        if not text:
            raise SpeechError("No speech was detected. Check your microphone and try again.", 422)
        return {"text": text, "duration_s": round(float(info.duration), 1), "language": info.language}


speech_service = SpeechService()
