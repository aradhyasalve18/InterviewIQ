"""Downloads the local Faster-Whisper model once (needs internet this one time). Afterwards speech works offline."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.config import WHISPER_MODEL, WHISPER_MODEL_DIR  # noqa: E402

from faster_whisper import WhisperModel  # noqa: E402

print(f"Downloading '{WHISPER_MODEL}' to {WHISPER_MODEL_DIR} ...")
os.makedirs(WHISPER_MODEL_DIR, exist_ok=True)
WhisperModel(WHISPER_MODEL, device="cpu", compute_type="int8", download_root=WHISPER_MODEL_DIR)
print("Done. Speech recognition now works offline.")
