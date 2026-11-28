import audioop
import io
import os
import re
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import logfire
import numpy as np

from app.config import settings

_whisper_model = None
_TARGET_RATE = 16000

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


def _wav_format_code(audio_bytes: bytes) -> int | None:
    """Return the WAV format tag (1=PCM, 3=IEEE float) when present."""
    if len(audio_bytes) < 36 or audio_bytes[:4] != b"RIFF" or audio_bytes[8:12] != b"WAVE":
        return None
    # fmt chunk usually starts at offset 12.
    offset = 12
    while offset + 8 <= len(audio_bytes):
        chunk_id = audio_bytes[offset : offset + 4]
        chunk_size = struct.unpack_from("<I", audio_bytes, offset + 4)[0]
        if chunk_id == b"fmt " and chunk_size >= 2 and offset + 10 <= len(audio_bytes):
            return struct.unpack_from("<H", audio_bytes, offset + 8)[0]
        offset += 8 + chunk_size + (chunk_size % 2)
    return None


def _parse_wav_chunks(audio_bytes: bytes) -> tuple[dict, bytes]:
    """Parse fmt + data chunks from a RIFF/WAVE buffer without relying on wave.open."""
    if len(audio_bytes) < 12 or audio_bytes[:4] != b"RIFF" or audio_bytes[8:12] != b"WAVE":
        raise ValueError("Not a WAV recording.")
    offset = 12
    fmt: dict | None = None
    data = b""
    while offset + 8 <= len(audio_bytes):
        chunk_id = audio_bytes[offset : offset + 4]
        chunk_size = struct.unpack_from("<I", audio_bytes, offset + 4)[0]
        chunk_data = audio_bytes[offset + 8 : offset + 8 + chunk_size]
        if chunk_id == b"fmt " and chunk_size >= 16:
            audio_format, channels, rate, _byte_rate, _block_align, bits = struct.unpack_from(
                "<HHIIHH", chunk_data, 0
            )
            fmt = {
                "format": audio_format,
                "channels": channels,
                "rate": rate,
                "bits": bits,
            }
        elif chunk_id == b"data":
            data = chunk_data
        offset += 8 + chunk_size + (chunk_size % 2)
        if fmt is not None and data:
            break
    if fmt is None or not data:
        raise ValueError("WAV recording is missing audio data.")
    return fmt, data


def _resample_mono(audio: np.ndarray, rate: int, target_rate: int) -> np.ndarray:
    if rate == target_rate or audio.size == 0:
        return audio.astype(np.float32, copy=False)
    duration = audio.size / float(rate)
    target_len = max(1, int(round(duration * target_rate)))
    return np.interp(
        np.linspace(0, audio.size - 1, target_len),
        np.arange(audio.size),
        audio,
    ).astype(np.float32)


def _wav_bytes_to_float32(audio_bytes: bytes, target_rate: int = _TARGET_RATE) -> np.ndarray:
    """Decode Streamlit/browser WAV into mono float32 at Whisper's sample rate.

    Avoids PyAV (`av.open`), which breaks with some `av` wheels on BytesIO input.
    Handles PCM and IEEE-float WAV used by browsers.
    """
    format_code = _wav_format_code(audio_bytes)

    # IEEE float WAV (format 3) — stdlib wave.open cannot read this.
    if format_code == 3:
        fmt, frames = _parse_wav_chunks(audio_bytes)
        audio = np.frombuffer(frames, dtype="<f4").astype(np.float32)
        if fmt["channels"] > 1:
            audio = audio.reshape(-1, fmt["channels"]).mean(axis=1)
        return np.clip(_resample_mono(audio, fmt["rate"], target_rate), -1.0, 1.0)

    # Integer PCM path (Streamlit default: 16-bit mono @ 16 kHz).
    with wave.open(io.BytesIO(audio_bytes), "rb") as wf:
        channels = wf.getnchannels()
        sample_width = wf.getsampwidth()
        rate = wf.getframerate()
        frames = wf.readframes(wf.getnframes())

    if not frames:
        return np.zeros(0, dtype=np.float32)

    if sample_width != 2:
        frames = audioop.lin2lin(frames, sample_width, 2)
        sample_width = 2
    if channels > 1:
        frames = audioop.tomono(frames, sample_width, 0.5, 0.5)
        channels = 1
    if rate != target_rate:
        frames, _ = audioop.ratecv(frames, sample_width, channels, rate, target_rate, None)

    return np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0


def _normalize_audio(audio: np.ndarray) -> np.ndarray:
    """Boost quiet laptop-mic clips so Whisper can hear them."""
    peak = float(np.max(np.abs(audio))) if audio.size else 0.0
    logfire.info(f"Voice peak amplitude: {peak:.4f}")
    if peak < 1e-6:
        return audio
    # Target ~0.8 peak without clipping; skip if already loud enough.
    if peak < 0.25:
        audio = audio * (0.8 / peak)
        audio = np.clip(audio, -1.0, 1.0)
    return audio.astype(np.float32, copy=False)


def _to_audio_array(audio_bytes: bytes) -> np.ndarray:
    """Prefer native WAV decoding; fall back to a temp file for other formats."""
    if len(audio_bytes) >= 12 and audio_bytes[:4] == b"RIFF" and audio_bytes[8:12] == b"WAVE":
        return _normalize_audio(_wav_bytes_to_float32(audio_bytes))

    # Non-WAV fallback: write to disk so FFmpeg/PyAV can probe a real path.
    with tempfile.NamedTemporaryFile(suffix=".audio", delete=False) as tmp:
        tmp.write(audio_bytes)
        path = tmp.name
    try:
        from faster_whisper.audio import decode_audio

        return _normalize_audio(decode_audio(path, sampling_rate=_TARGET_RATE))
    finally:
        Path(path).unlink(missing_ok=True)


def _run_whisper(audio: np.ndarray, *, vad_filter: bool) -> str:
    segments, _info = _get_whisper().transcribe(
        audio,
        language="en",
        beam_size=1,
        vad_filter=vad_filter,
        condition_on_previous_text=False,
        initial_prompt=_VOCABULARY,
    )
    return " ".join(segment.text.strip() for segment in segments).strip()


def transcribe(audio_bytes: bytes) -> str:
    """Turn a recorded voice question into text."""
    with logfire.span("🎙️ Speech to text"):
        if not audio_bytes:
            raise ValueError("Empty audio recording. Hold the mic and speak clearly, then send.")

        audio = _to_audio_array(audio_bytes)
        if audio.size == 0:
            raise ValueError("No audio samples found in the recording. Please try again.")

        duration_s = float(audio.size) / _TARGET_RATE
        peak = float(np.max(np.abs(audio))) if audio.size else 0.0
        logfire.info(f"Voice clip length: {duration_s:.2f}s")
        if duration_s < 0.35:
            raise ValueError("Recording was too short. Hold the mic a bit longer and speak clearly.")

        # Peak ~0 means the browser captured silence (wrong/muted mic), not an app bug.
        if peak < 1e-4:
            raise ValueError(
                "Your browser recorded silence (microphone is muted, disabled, or not selected). "
                "You do not need Bluetooth. Use the laptop mic: Windows Settings → Privacy → "
                "Microphone → allow apps, then in the browser allow mic access for localhost, "
                "and choose 'Internal Microphone'. Test the mic in Windows Sound settings first."
            )

        # Browser/laptop mics are often quiet; VAD can drop the whole clip as "silence".
        # Prefer no VAD first, then a soft VAD pass only if needed.
        text = _run_whisper(audio, vad_filter=False)
        if not text:
            logfire.info("Empty transcript without VAD — retrying with soft VAD.")
            text = _run_whisper(audio, vad_filter=True)

        if not text:
            raise ValueError(
                "Could not hear clear speech in the recording. "
                "Check the browser mic permission, speak closer to the mic, and try again."
            )
        return text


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
