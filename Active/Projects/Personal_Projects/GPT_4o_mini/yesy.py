from IPython.display import display, Image, Audio

import base64
import time
from openai import OpenAI
import os
import requests
from pathlib import Path
import pygame

client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY", "<your OpenAI API key if not set as env var>"))

response = requests.post(
    "https://api.openai.com/v1/audio/speech",
    headers={
        "Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}",
    },
    json={
        "model": "tts-1-1106",
        "input": "test",
        "voice": "onyx",
    },
)

# Collect the audio from the response
audio = b""
for chunk in response.iter_content(chunk_size=1024 * 1024):
    audio += chunk

# Save the audio to a file
audio_file_path = Path("output.mp3")
with open(audio_file_path, 'wb') as f:
    f.write(audio)

# Initialize pygame mixer and play the audio
pygame.mixer.init()
pygame.mixer.music.load(str(audio_file_path))
pygame.mixer.music.play()

# Keep the program running while the audio plays
while pygame.mixer.music.get_busy():
    pygame.time.Clock().tick(10)