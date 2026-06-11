"""
voice.py — Audio I/O helpers for the agent.

Requires:  pip install sounddevice scipy groq

Public API:
    record_audio()     → temp wav path
    transcribe(path)   → text string (Groq Whisper)
    speak(text, voice) → plays audio via sounddevice
"""
from __future__ import annotations
import io
import os
import tempfile

from config import RECORD_SECONDS, RECORD_RATE


# ═══════════════════════════════════════════════════════════════════════════════
# §1  GROQ CLIENT (lazy singleton)
# ═══════════════════════════════════════════════════════════════════════════════

_groq_voice_client = None

def _client():
    global _groq_voice_client
    if _groq_voice_client is None:
        try:
            from groq import Groq
        except ImportError:
            raise RuntimeError("Voice requires groq SDK — run: pip install groq")
        key = os.environ.get("GROQ_API_KEY")
        if not key:
            raise RuntimeError("GROQ_API_KEY not set in environment.")
        _groq_voice_client = Groq(api_key=key)
    return _groq_voice_client


# ═══════════════════════════════════════════════════════════════════════════════
# §2  RECORDING
# ═══════════════════════════════════════════════════════════════════════════════

def record_audio() -> str:
    """Record RECORD_SECONDS of mono audio from the default microphone.
    Returns the path to a temporary WAV file.

    Requires: pip install sounddevice scipy"""
    try:
        import sounddevice as sd
        import scipy.io.wavfile as wio
    except ImportError:
        raise RuntimeError("Voice input requires sounddevice + scipy — run: pip install sounddevice scipy")

    n_samples = int(RECORD_SECONDS * RECORD_RATE)
    recording = sd.rec(n_samples, samplerate=RECORD_RATE, channels=1, dtype="int16")
    sd.wait()

    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    wio.write(tmp.name, RECORD_RATE, recording)
    return tmp.name


# ═══════════════════════════════════════════════════════════════════════════════
# §3  TRANSCRIPTION
# ═══════════════════════════════════════════════════════════════════════════════

def transcribe(path: str) -> str:
    """Transcribe a WAV file using Groq Whisper.
    Returns the transcribed text string."""
    with open(path, "rb") as f:
        result = _client().audio.transcriptions.create(
            file=f,
            model="whisper-large-v3-turbo",
            language="en",
            temperature=0.0,
        )
    return result.text


# ═══════════════════════════════════════════════════════════════════════════════
# §4  TEXT-TO-SPEECH
# ═══════════════════════════════════════════════════════════════════════════════

def speak(text: str, voice: str) -> None:
    """Synthesise text to speech and play it through the default audio device.

    text  : Text to speak
    voice : One of the GROQ_VOICES — autumn | diana | hannah | austin | daniel | troy

    Requires: pip install sounddevice scipy"""
    try:
        import sounddevice as sd
        import scipy.io.wavfile as wio
    except ImportError:
        raise RuntimeError("Voice output requires sounddevice + scipy — run: pip install sounddevice scipy")

    resp = _client().audio.speech.create(
        model="canopylabs/orpheus-v1-english",
        voice=voice,
        input=text,
        response_format="wav",
    )
    rate, data = wio.read(io.BytesIO(resp.read()))
    sd.play(data, samplerate=rate)
    sd.wait()
