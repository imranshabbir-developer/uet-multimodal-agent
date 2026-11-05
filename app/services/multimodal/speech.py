import io
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import logfire

from app.config import settings

_whisper_model = None

# Uses the Windows built-in voice (System.Speech), so no model download is needed.
_TTS_SCRIPT = (
    "Add-Type -AssemblyName System.Speech; "
    "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
    "$s.SetOutputToWaveFile($env:TTS_OUT); "
    "$s.Speak([IO.File]::ReadAllText($env:TTS_IN)); "
    "$s.Dispose()"
)
_MAX_SPOKEN_CHARS = 1500

# Domain words help Whisper spell names it would otherwise mishear (e.g. "UIT" for UET).
_VOCABULARY = (
    "UET Lahore, University of Engineering and Technology, MS, M.Sc., M.Phil., MBA, "
    "Data Science, Computer Science, Artificial Intelligence, Software Engineering, "
    "admission, fee, semester, campus, courses, scholarship, ECAT, GAT, HEC, "
    "ITU, FAST-NUCES, LUMS, COMSATS."
)


def _get_whisper():
    global _whisper_model
    if _whisper_model is None:
        from faster_whisper import WhisperModel

        with logfire.span("🎙️ Loading Whisper model", model=settings.WHISPER_MODEL):
            _whisper_model = WhisperModel(settings.WHISPER_MODEL, device="cpu", compute_type="int8")
    return _whisper_model


def transcribe(audio_bytes: bytes) -> str:
    """Turn a recorded voice question into text."""
    with logfire.span("🎙️ Speech to text"):
        segments, _info = _get_whisper().transcribe(
            io.BytesIO(audio_bytes),
            language="en",
            beam_size=1,
            vad_filter=True,
            initial_prompt=_VOCABULARY,
        )
        return " ".join(segment.text.strip() for segment in segments).strip()


def _plain_text(markdown: str) -> str:
    text = re.sub(r"`{1,3}[^`]*`{1,3}", " ", markdown)
    text = re.sub(r"[#*_>|\[\]]", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:_MAX_SPOKEN_CHARS]


def synthesize(text: str) -> bytes:
    """Read an answer aloud and return it as WAV bytes."""
    if sys.platform != "win32":
        raise RuntimeError("Spoken replies use the Windows built-in voice and only run on Windows.")
    with logfire.span("🔊 Text to speech"), tempfile.TemporaryDirectory() as tmp:
        text_path = Path(tmp) / "reply.txt"
        wav_path = Path(tmp) / "reply.wav"
        text_path.write_text(_plain_text(text), encoding="utf-8")
        subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", _TTS_SCRIPT],
            env={**os.environ, "TTS_IN": str(text_path), "TTS_OUT": str(wav_path)},
            check=True,
            capture_output=True,
            timeout=120,
        )
        return wav_path.read_bytes()
