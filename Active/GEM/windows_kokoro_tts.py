
import os
import sys
import soundfile as sf
import numpy as np

# --- WINDOWS SETUP: Configure eSpeak Path ---
if os.name == 'nt':  # 'nt' means Windows
    # Default install location for eSpeak NG
    espeak_path = r"C:\Program Files\eSpeak NG"
    
    # Check if it exists and add to PATH temporarily for this script
    if os.path.exists(espeak_path):
        print(f"✅ Found eSpeak-ng at: {espeak_path}")
        os.environ['PATH'] += ';' + espeak_path
        os.environ['PHONEMIZER_ESPEAK_PATH'] = espeak_path
    else:
        print("⚠️  WARNING: eSpeak-ng not found at default location (C:\Program Files\eSpeak NG).")
        print("    If you installed it elsewhere, please add that folder to your System PATH manually.")
# --------------------------------------------

from kokoro import KPipeline

# ================= CONFIGURATION =================
# 🇺🇸 'a' => American English
# Options: 'af_heart', 'af_bella', 'af_nicole', 'af_sky', etc.
LANG_CODE = 'a' 
VOICE_NAME = 'af_heart' 

TEXT_TO_SPEAK = """
Kokoro is an open-weight TTS model. 
Since you are running this on Windows, I have automatically configured the system path 
so that the phonemizer can find the required libraries.
"""
# =================================================

def main():
    print(f"Loading Kokoro Pipeline (Lang: {LANG_CODE})...")
    
    # This downloads model weights (~300MB) on the first run
    try:
        pipeline = KPipeline(lang_code=LANG_CODE)
    except Exception as e:
        print("
❌ Error initializing Pipeline. Is eSpeak installed?")
        print(f"Error details: {e}")
        return

    print(f"Generating audio using voice: {VOICE_NAME}...")
    
    generator = pipeline(
        TEXT_TO_SPEAK, 
        voice=VOICE_NAME, 
        speed=1, 
        split_pattern=r'\n+'
    )

    all_audio_pieces = []

    print("Processing chunks...")
    for i, (graphemes, phonemes, audio) in enumerate(generator):
        print(f"  > Chunk {i}: {graphemes[:40]}...")
        all_audio_pieces.append(audio)

    if all_audio_pieces:
        full_audio = np.concatenate(all_audio_pieces)
        output_filename = "windows_output.wav"
        sf.write(output_filename, full_audio, 24000)
        print(f"
✅ Success! Saved to: {os.path.abspath(output_filename)}")
    else:
        print("No audio generated.")

if __name__ == "__main__":
    main()
