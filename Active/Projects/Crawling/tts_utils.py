# Standard Library Imports
import os

# Local Imports
from agent_types import KPipeline # Import potentially None KPipeline

# --- Global State ---
tts_pipeline = None

def initialize_tts():
    """Initializes the global TTS pipeline if KPipeline is available."""
    global tts_pipeline
    if KPipeline: # Check if Kokoro was imported successfully
        try:
            # Initialize the TTS pipeline (using American English here; adjust lang_code if needed)
            # Consider making lang_code configurable
            tts_pipeline = KPipeline(lang_code='a')
            print("Successfully initialized TTS pipeline.")
        except Exception as e:
            print(f"Warning: Failed to initialize TTS pipeline: {e}")
            tts_pipeline = None # Ensure it's None if init fails
    else:
        print("TTS Engine (Kokoro/KPipeline) not available. TTS disabled.")
        tts_pipeline = None

# You might want to call initialize_tts() early in your main application startup.
