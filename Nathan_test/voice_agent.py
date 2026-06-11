import os, tempfile, sounddevice as sd, numpy as np
import scipy.io.wavfile as wav
import io
from groq import Groq

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

# --- CONFIG ---
RATE = 16000
RECORD_SECONDS = 5
VOICE = "autumn"  # options: autumn, diana, hannah, austin, daniel, troy
SYSTEM_PROMPT = """You are a helpful voice assistant. 
Keep responses concise and conversational — under 3 sentences."""


def record_audio():
    print("\n🎙️  Listening...")
    recording = sd.rec(int(RECORD_SECONDS * RATE), samplerate=RATE, channels=1, dtype='int16')
    sd.wait()
    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    wav.write(tmp.name, RATE, recording)
    return tmp.name


def transcribe(audio_path):
    with open(audio_path, "rb") as f:
        result = client.audio.transcriptions.create(
            file=f,
            model="whisper-large-v3-turbo",
            language="en",
            temperature=0.0
        )
    return result.text


def chat(user_text, history):
    history.append({"role": "user", "content": user_text})
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "system", "content": SYSTEM_PROMPT}] + history,
        max_tokens=200
    )
    reply = response.choices[0].message.content
    history.append({"role": "assistant", "content": reply})
    return reply, history


def speak(text):
    print("🔊 Speaking...")
    response = client.audio.speech.create(
        model="canopylabs/orpheus-v1-english",
        voice=VOICE,
        input=text,
        response_format="wav"
    )
    audio_bytes = io.BytesIO(response.read())
    sample_rate, data = wav.read(audio_bytes)
    sd.play(data, samplerate=sample_rate)
    sd.wait()


# --- MAIN LOOP ---
history = []
print(f"Voice agent ready (voice: {VOICE}). Press Ctrl+C to quit.\n")

while True:
    audio_file = record_audio()
    transcript = transcribe(audio_file)
    os.unlink(audio_file)

    if not transcript.strip():
        print("(no speech detected, listening again...)")
        continue

    print(f"You: {transcript}")
    reply, history = chat(transcript, history)
    print(f"Agent: {reply}\n")
    speak(reply)