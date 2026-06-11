
import soundfile as sf
import numpy as np
from kokoro import KPipeline
import sys

# ================= CONFIGURATION =================
LANG_CODE = 'a' 
VOICE_NAME = 'af_heart'
TEXT_TO_SPEAK = """
[Kokoro](/kˈOkəɹO/) is an open-weight TTS model with 82 million parameters. 
Despite its lightweight architecture, it delivers comparable quality to larger models 
while being significantly faster and more cost-efficient.
"""
# =================================================

def main():
    try:
        print(f"Loading Kokoro Pipeline (Lang: {LANG_CODE})...")
        pipeline = KPipeline(lang_code=LANG_CODE)
        
        print(f"Generating audio using voice: {VOICE_NAME}...")
        
        generator = pipeline(
            TEXT_TO_SPEAK, 
            voice=VOICE_NAME, 
            speed=1, 
            split_pattern=r'\n+'
        )

        all_audio_pieces = []

        for i, (graphemes, phonemes, audio) in enumerate(generator):
            print(f"Chunk {i}: {graphemes[:30]}...") 
            all_audio_pieces.append(audio)

        if all_audio_pieces:
            full_audio = np.concatenate(all_audio_pieces)
            
            output_filename = "output.wav"
            sf.write(output_filename, full_audio, 24000)
            print(f"Success! Audio saved to '{output_filename}'") 
        else:
            print("No audio generated.")
    except ModuleNotFoundError as e:
        print(f"Error: {e}. One or more required Python modules (like kokoro, soundfile, torch, numpy) are not installed.", file=sys.stderr)
        print("Please run: pip install kokoro>=0.9.4 soundfile torch numpy", file=sys.stderr)
    except RuntimeError as e:
        print(f"Runtime Error: {e}. This often happens if espeak-ng is not installed or not found in PATH.", file=sys.stderr)
        print("For Windows, ensure espeak-ng is installed from its releases page and its path is in System Environment Variables.", file=sys.stderr)
    except Exception as e:
        print(f"An unexpected error occurred: {e}", file=sys.stderr)

if __name__ == "__main__":
    main()
