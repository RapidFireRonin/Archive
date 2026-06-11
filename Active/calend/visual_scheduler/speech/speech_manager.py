"""Speech Manager for handling speech input and output."""

import threading
import tempfile
import os
import wave
import pyaudio
import requests
from typing import Optional, Callable
from PyQt6.QtCore import QObject, pyqtSignal, QThread
import soundfile as sf
import numpy as np

try:
    import speech_recognition as sr
except ImportError:
    sr = None

try:
    from kokoro import KPipeline
    KOKORO_AVAILABLE = True
except ImportError:
    KOKORO_AVAILABLE = False
    KPipeline = None


class SpeechRecognitionThread(QThread):
    """Thread for handling speech recognition without blocking UI."""
    
    speech_recognized = pyqtSignal(str)  # Recognized text
    error_occurred = pyqtSignal(str)     # Error message
    
    def __init__(self, recognizer, microphone, timeout=5, phrase_time_limit=10):
        super().__init__()
        self.recognizer = recognizer
        self.microphone = microphone
        self.timeout = timeout
        self.phrase_time_limit = phrase_time_limit
        self.is_listening = False
    
    def run(self):
        """Listen for speech and recognize it."""
        try:
            self.is_listening = True
            with self.microphone as source:
                # Adjust for ambient noise
                self.recognizer.adjust_for_ambient_noise(source, duration=1)
            
            with self.microphone as source:
                # Listen for audio
                audio = self.recognizer.listen(
                    source, 
                    timeout=self.timeout, 
                    phrase_time_limit=self.phrase_time_limit
                )
            
            # Recognize speech using Google's service
            text = self.recognizer.recognize_google(audio)
            self.speech_recognized.emit(text)
            
        except sr.WaitTimeoutError:
            self.error_occurred.emit("Listening timeout - no speech detected")
        except sr.UnknownValueError:
            self.error_occurred.emit("Could not understand the speech")
        except sr.RequestError as e:
            self.error_occurred.emit(f"Speech recognition error: {e}")
        except Exception as e:
            self.error_occurred.emit(f"Unexpected error: {e}")
        finally:
            self.is_listening = False


class TextToSpeechThread(QThread):
    """Thread for handling text-to-speech without blocking UI."""
    
    speech_completed = pyqtSignal()      # Speech playback completed
    error_occurred = pyqtSignal(str)     # Error message
    
    def __init__(self, text: str, voice: str = "af_sky", use_kokoro_direct: bool = True):
        super().__init__()
        self.text = text
        self.voice = voice
        self.use_kokoro_direct = use_kokoro_direct
        self.kokoro_url = "http://localhost:8880"  # Fallback URL
    
    def run(self):
        """Convert text to speech and play it."""
        try:
            if self.use_kokoro_direct and KOKORO_AVAILABLE:
                self._generate_with_kokoro_direct()
            else:
                self._generate_with_kokoro_api()
        except Exception as e:
            self.error_occurred.emit(f"TTS error: {e}")
    
    def _generate_with_kokoro_direct(self):
        """Generate speech using Kokoro library directly."""
        try:
            # Initialize Kokoro pipeline
            pipeline = KPipeline(lang_code='a')  # American English
            
            # Generate audio
            generator = pipeline(self.text, voice=self.voice, speed=1.0)
            
            # Combine all audio chunks
            audio_chunks = []
            for i, (gs, ps, audio) in enumerate(generator):
                audio_chunks.append(audio)
            
            if audio_chunks:
                # Concatenate all audio chunks
                full_audio = np.concatenate(audio_chunks)
                
                # Save to temporary file
                with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
                    temp_file_path = temp_file.name
                
                # Write audio file
                sf.write(temp_file_path, full_audio, 24000)
                
                # Play the audio file
                self._play_audio_file(temp_file_path)
                
                # Clean up temporary file
                os.unlink(temp_file_path)
                
                self.speech_completed.emit()
            else:
                self.error_occurred.emit("No audio generated from text")
                
        except Exception as e:
            # If Kokoro direct fails, try API fallback
            self.error_occurred.emit(f"Kokoro direct generation error: {e}. Trying API fallback...")
            self._generate_with_kokoro_api()
    
    def _generate_with_kokoro_api(self):
        """Generate speech using Kokoro-FastAPI (fallback method)."""
        try:
            # Make request to Kokoro-FastAPI
            response = requests.post(
                f"{self.kokoro_url}/v1/audio/speech",
                json={
                    "model": "kokoro",
                    "voice": self.voice,
                    "input": self.text,
                    "response_format": "mp3"
                },
                headers={"Authorization": "Bearer not-needed"},
                timeout=30
            )
            
            if response.status_code == 200:
                # Save audio to temporary file
                with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as temp_file:
                    temp_file.write(response.content)
                    temp_file_path = temp_file.name
                
                # Play the audio file
                self._play_audio_file(temp_file_path)
                
                # Clean up temporary file
                os.unlink(temp_file_path)
                
                self.speech_completed.emit()
            else:
                self.error_occurred.emit(f"TTS API error: {response.status_code} - {response.text}")
                
        except requests.exceptions.ConnectionError:
            self.error_occurred.emit("TTS not available. Please install 'kokoro' library with: pip install kokoro soundfile numpy, or run Kokoro-FastAPI server on http://localhost:8880")
        except requests.exceptions.Timeout:
            self.error_occurred.emit("TTS request timed out")
        except Exception as e:
            self.error_occurred.emit(f"TTS API error: {e}")
    
    def _play_audio_file(self, file_path: str):
        """Play audio file using system default player."""
        try:
            if os.name == 'nt':  # Windows
                os.system(f'start "" "{file_path}"')
            elif os.name == 'posix':  # macOS and Linux
                os.system(f'open "{file_path}"' if os.uname().sysname == 'Darwin' else f'xdg-open "{file_path}"')
        except Exception as e:
            raise Exception(f"Could not play audio file: {e}")


class SpeechManager(QObject):
    """Manager for speech input and output functionality."""
    
    # Signals
    speech_recognized = pyqtSignal(str)  # Emitted when speech is recognized
    speech_completed = pyqtSignal()      # Emitted when TTS playback is completed
    error_occurred = pyqtSignal(str)     # Emitted when an error occurs
    listening_started = pyqtSignal()     # Emitted when listening starts
    listening_stopped = pyqtSignal()     # Emitted when listening stops
    
    def __init__(self, kokoro_url: str = "http://localhost:8880"):
        super().__init__()
        self.kokoro_url = kokoro_url
        self.voice = "af_sky"  # Default voice
        self.use_kokoro_direct = KOKORO_AVAILABLE  # Prefer direct library if available
        
        # Speech recognition setup
        self.speech_recognition_available = sr is not None
        if self.speech_recognition_available:
            self.recognizer = sr.Recognizer()
            self.microphone = sr.Microphone()
        else:
            self.recognizer = None
            self.microphone = None
        
        # Threads
        self.speech_thread = None
        self.tts_thread = None
        
        # State
        self.is_listening = False
        self.is_speaking = False
    
    def is_speech_recognition_available(self) -> bool:
        """Check if speech recognition is available."""
        return self.speech_recognition_available
    
    def is_tts_available(self) -> bool:
        """Check if text-to-speech is available."""
        # Check if Kokoro library is available first
        if KOKORO_AVAILABLE:
            return True
        
        # Fallback to checking Kokoro-FastAPI connection
        try:
            response = requests.get(f"{self.kokoro_url}/docs", timeout=5)
            return response.status_code == 200
        except:
            return False
    
    def start_listening(self, timeout: int = 5, phrase_time_limit: int = 10):
        """Start listening for speech input."""
        if not self.speech_recognition_available:
            self.error_occurred.emit("Speech recognition not available. Install 'speechrecognition' and 'pyaudio' packages.")
            return
        
        if self.is_listening:
            self.error_occurred.emit("Already listening for speech")
            return
        
        # Create and start speech recognition thread
        self.speech_thread = SpeechRecognitionThread(
            self.recognizer, 
            self.microphone, 
            timeout, 
            phrase_time_limit
        )
        
        # Connect signals
        self.speech_thread.speech_recognized.connect(self._on_speech_recognized)
        self.speech_thread.error_occurred.connect(self._on_speech_error)
        self.speech_thread.finished.connect(self._on_listening_finished)
        
        # Start listening
        self.is_listening = True
        self.listening_started.emit()
        self.speech_thread.start()
    
    def stop_listening(self):
        """Stop listening for speech input."""
        if self.speech_thread and self.speech_thread.isRunning():
            self.speech_thread.terminate()
            self.speech_thread.wait()
        
        self.is_listening = False
        self.listening_stopped.emit()
    
    def speak_text(self, text: str, voice: Optional[str] = None):
        """Convert text to speech and play it."""
        if self.is_speaking:
            self.error_occurred.emit("Already speaking. Please wait for current speech to finish.")
            return
        
        if not text.strip():
            self.error_occurred.emit("No text provided for speech")
            return
        
        # Use provided voice or default
        voice_to_use = voice or self.voice
        
        # Create and start TTS thread
        self.tts_thread = TextToSpeechThread(text, voice_to_use, self.use_kokoro_direct)
        
        # Connect signals
        self.tts_thread.speech_completed.connect(self._on_speech_completed)
        self.tts_thread.error_occurred.connect(self._on_tts_error)
        
        # Start speaking
        self.is_speaking = True
        self.tts_thread.start()
    
    def set_voice(self, voice: str):
        """Set the default voice for text-to-speech."""
        self.voice = voice
    
    def get_available_voices(self) -> list:
        """Get list of available voices."""
        # Standard Kokoro voices
        default_voices = [
            "af_sky", "af_bella", "af_sarah", "af_heart", "af_nicole",
            "am_adam", "am_michael", "bf_emma", "bf_isabella", "bm_george"
        ]
        
        if not KOKORO_AVAILABLE:
            # Try to get voices from API if direct library not available
            try:
                response = requests.get(f"{self.kokoro_url}/v1/models", timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    voices = []
                    if 'data' in data:
                        for model in data['data']:
                            if 'id' in model:
                                voices.append(model['id'])
                    return voices if voices else default_voices
            except:
                pass
        
        return default_voices
    
    def _on_speech_recognized(self, text: str):
        """Handle recognized speech."""
        self.speech_recognized.emit(text)
    
    def _on_speech_error(self, error: str):
        """Handle speech recognition error."""
        self.is_listening = False
        self.error_occurred.emit(error)
        self.listening_stopped.emit()
    
    def _on_listening_finished(self):
        """Handle listening finished."""
        self.is_listening = False
        self.listening_stopped.emit()
    
    def _on_speech_completed(self):
        """Handle TTS completion."""
        self.is_speaking = False
        self.speech_completed.emit()
    
    def _on_tts_error(self, error: str):
        """Handle TTS error."""
        self.is_speaking = False
        self.error_occurred.emit(error)
    
    def cleanup(self):
        """Clean up resources."""
        self.stop_listening()
        
        if self.tts_thread and self.tts_thread.isRunning():
            self.tts_thread.terminate()
            self.tts_thread.wait()