# kokoro_handler.py

import logging
from PyQt5.QtCore import QObject, QThread, pyqtSignal
import sounddevice as sd
import numpy as np

# --- Voice Definitions (Unchanged from last version) ---
AVAILABLE_VOICES = {
    # American English - Female
    "US Female: Bella": "af_bella",
    "US Female: Sarah": "af_sarah",
    "US Female: Heart": "af_heart",
    
    # American English - Male
    "US Male: Adam": "am_adam",
    "US Male: Michael": "am_michael",

    # British English - Female
    "UK Female: Emma": "bf_emma",

    # British English - Male
    "UK Male: George": "bm_george",
    
    # Spanish Voices (Verified and Correct)
    "Spanish Female (Dora)": "ef_dora",
    "Spanish Male (Alex)": "em_alex",
    "Spanish Male (Santa)": "em_santa",
}

class TTSWorker(QThread):
    """A dedicated worker thread to handle TTS generation and playback."""
    status_update = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, pipeline, text, voice_code):
        super().__init__()
        self.pipeline = pipeline
        self.text = text
        self.voice_code = voice_code

    def run(self):
        try:
            self.status_update.emit("Generating speech...")
            generator = self.pipeline(self.text, voice=self.voice_code)
            
            audio_chunks = [audio for i, (gs, ps, audio) in enumerate(generator)]
            if not audio_chunks: raise ValueError("Kokoro TTS did not produce audio.")

            full_audio = np.concatenate(audio_chunks)

            self.status_update.emit("Playing audio...")
            sd.play(full_audio, samplerate=24000)
            sd.wait()
            self.status_update.emit("Finished playing audio.")

        except Exception as e:
            logging.error(f"Error in TTSWorker: {e}", exc_info=True)
            self.error.emit(str(e))


class KokoroManager(QObject):
    """Manages Kokoro TTS functionality with multiple language pipelines."""
    status_update = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        # --- FIX 1: Use a dictionary to hold multiple pipelines ---
        self.pipelines = {}
        self.tts_worker = None
        self._initialize_pipelines() # Renamed for clarity

    def _initialize_pipelines(self):
        """Initializes separate pipelines for each required language."""
        try:
            from kokoro import KPipeline
            
            # --- FIX 2: Create a dedicated English pipeline ---
            try:
                # 'a' covers both American (af, am) and British (bf, bm) voices
                self.pipelines['en'] = KPipeline(lang_code='a') 
                logging.info("Kokoro English TTS Pipeline initialized successfully.")
            except Exception as e:
                logging.error(f"Failed to initialize Kokoro English pipeline: {e}", exc_info=True)

            # --- FIX 3: Create a dedicated Spanish pipeline ---
            try:
                self.pipelines['es'] = KPipeline(lang_code='e')
                logging.info("Kokoro Spanish TTS Pipeline initialized successfully.")
            except Exception as e:
                logging.error(f"Failed to initialize Kokoro Spanish pipeline: {e}", exc_info=True)

        except ImportError:
            logging.error("Kokoro library not found. TTS will be disabled.")
            self.pipelines = {}

    def is_available(self):
        """Checks if at least one TTS pipeline was initialized successfully."""
        return bool(self.pipelines)

    def get_available_voices(self):
        """Returns the list of user-friendly voice names."""
        return list(AVAILABLE_VOICES.keys())

    def speak(self, text: str, voice_name: str):
        """
        Selects the correct language pipeline and plays speech in a non-blocking thread.
        """
        if not self.is_available() or (self.tts_worker and self.tts_worker.isRunning()):
            return

        voice_code = AVAILABLE_VOICES.get(voice_name)
        if not voice_code:
            self.error.emit(f"Unknown voice name: {voice_name}")
            return

        # --- FIX 4: INTELLIGENTLY CHOOSE THE CORRECT PIPELINE BASED ON THE VOICE ---
        selected_pipeline = None
        if voice_code.startswith('e'):  # ef_dora, em_alex, etc.
            selected_pipeline = self.pipelines.get('es')
        else:  # af_, am_, bf_, bm_ for English
            selected_pipeline = self.pipelines.get('en')

        if not selected_pipeline:
            self.error.emit(f"The required language pipeline for voice '{voice_name}' is not available.")
            return

        self.tts_worker = TTSWorker(selected_pipeline, text, voice_code)
        self.tts_worker.status_update.connect(self.status_update)
        self.tts_worker.error.connect(self.error)
        self.tts_worker.start()