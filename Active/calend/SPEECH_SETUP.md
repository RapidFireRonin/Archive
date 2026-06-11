# Speech Input/Output Setup Guide

Visual Scheduler now supports speech input (voice commands) and speech output (text-to-speech responses) using advanced AI technologies.

## Features

- 🎤 **Voice Input**: Speak your calendar commands naturally
- 🔊 **Voice Output**: Hear AI responses spoken aloud
- 🤖 **AI-Powered**: Uses Google Speech Recognition and Kokoro TTS
- 🎯 **Seamless Integration**: Works with all existing AI commands

## Quick Setup

### Option 1: Direct Kokoro Library (Recommended)

Install the Kokoro library directly for better performance:

```bash
python install_kokoro.py
```

This will install:
- `kokoro` - The TTS library
- `soundfile` - Audio file handling
- `numpy` - Numerical operations

### Option 2: Kokoro-FastAPI Server

Run the automated setup script for the API server approach:

```bash
python setup_speech.py
```

This script will:
1. Install required dependencies
2. Set up the Kokoro-FastAPI server
3. Configure speech recognition
4. Start the TTS server

## Manual Setup

### Prerequisites

1. **Install astral-uv** (if not already installed):
   ```bash
   # Windows (PowerShell)
   irm https://astral.sh/uv/install.ps1 | iex
   
   # macOS/Linux
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

2. **Install espeak-ng** (optional but recommended):
   ```bash
   # Windows (Chocolatey)
   choco install espeak
   
   # macOS
   brew install espeak-ng
   
   # Ubuntu/Debian
   sudo apt-get install espeak-ng
   ```

3. **Install Python dependencies**:
   ```bash
   pip install speechrecognition pyaudio requests
   ```

### Kokoro-FastAPI Setup

1. **Clone the repository**:
   ```bash
   git clone https://github.com/remsky/Kokoro-FastAPI.git
   cd Kokoro-FastAPI
   ```

2. **Download models** (if script exists):
   ```bash
   python download_models.py
   ```

3. **Start the server**:
   
   **Windows**:
   ```powershell
   .\start-cpu.ps1
   # OR for GPU support
   .\start-gpu.ps1
   ```
   
   **Linux/macOS**:
   ```bash
   ./start-cpu.sh
   # OR for GPU support
   ./start-gpu.sh
   ```
   
   **Direct UV command**:
   ```bash
   uv run main.py
   ```

4. **Verify server is running**:
   - API: http://localhost:8880
   - Documentation: http://localhost:8880/docs
   - Web Interface: http://localhost:8880/web

## Usage

### Voice Input (Speech-to-Text)

1. Click the 🎤 microphone button in the AI interface
2. The button will turn red (🔴) indicating it's listening
3. Speak your command clearly (you have 15 seconds)
4. The recognized text will appear in the input field
5. The command will be processed automatically

**Example voice commands**:
- "Schedule a meeting tomorrow at 2 PM"
- "Show me all events this week"
- "Delete the dentist appointment"
- "Create a daily standup at 9 AM"

### Voice Output (Text-to-Speech)

1. After receiving an AI response, click the 🔊 "Speak Response" button
2. The AI response will be spoken using the Kokoro TTS system
3. The status bar will show "Speaking response..." during playback

## Configuration

### Voice Settings

The default voice is `af_sky`. You can modify the voice in the speech manager:

```python
# Available voices
voices = [
    "af_sky",      # Default female voice
    "af_bella",    # Alternative female voice
    "af_sarah",    # Another female voice
    "af_heart",    # Female American English
    "af_nicole",   # Female American English
    "am_adam",     # Male American English
    "am_michael",  # Male American English
    "bf_emma",     # Female British English
    "bf_isabella", # Female British English
    "bm_george",   # Male British English
    "af_sky+af_bella"  # Voice combination
]
```

### Speech Recognition Settings

- **Timeout**: 10 seconds (how long to wait for speech to start)
- **Phrase Time Limit**: 15 seconds (maximum length of speech)
- **Language**: English (Google Speech Recognition)

## Troubleshooting

### Voice Input Issues

**"Speech recognition not available"**:
- Install missing packages: `pip install speechrecognition pyaudio`
- On Windows: `pip install pipwin && pipwin install pyaudio`
- On macOS: `brew install portaudio && pip install pyaudio`
- On Linux: `sudo apt-get install portaudio19-dev && pip install pyaudio`

**"Could not understand the speech"**:
- Speak more clearly and slowly
- Reduce background noise
- Check microphone permissions
- Ensure microphone is working

**"Listening timeout"**:
- Start speaking sooner after clicking the microphone
- Check if microphone is muted
- Try a different microphone

### Voice Output Issues

**"TTS not available" error**:
- Run `python install_kokoro.py` to install Kokoro library
- Alternative: Run `python setup_speech.py` for API server setup
- Manual install: `pip install kokoro soundfile numpy`

**Kokoro library issues**:
- Ensure you have Python 3.8 or higher
- On Windows, you might need Visual Studio Build Tools
- Try: `pip install --upgrade pip` then retry installation

**"Kokoro-FastAPI server is not available"**:
- Ensure the server is running at http://localhost:8880
- Check if the port is blocked by firewall
- Restart the Kokoro server
- Verify the server logs for errors

**"TTS request timed out"**:
- The server may be overloaded
- Try shorter text
- Restart the Kokoro server

**No audio playback**:
- Check system audio settings
- Ensure speakers/headphones are connected
- Try adjusting system volume
- Check if audio file is being created in temp directory

### Server Issues

**Kokoro server won't start**:
- Check if port 8880 is already in use
- Verify UV is properly installed
- Check server logs for specific errors
- Try running with different Python version

**Server crashes or stops**:
- Check available system memory
- Monitor CPU usage
- Look for error messages in console
- Try CPU version instead of GPU if having issues

## Advanced Configuration

### Custom Kokoro Server URL

If running Kokoro on a different port or server:

```python
# In main_window.py initialization
self.speech_manager = SpeechManager(kokoro_url="http://localhost:8881")
```

### Voice Combinations

Kokoro supports voice combinations for unique sounds:

```python
# Examples of voice combinations
voices = [
    "af_sky+af_bella",     # Blend two voices
    "af_sarah+af_sky",     # Different combination
]
```

### Performance Optimization

1. **For better speech recognition**:
   - Use a good quality microphone
   - Minimize background noise
   - Speak at normal pace and volume

2. **For better TTS performance**:
   - Use CPU version for stability
   - Use GPU version for speed (if available)
   - Keep text responses concise

## API Integration

The speech system uses standard APIs:

### Speech Recognition
- **Service**: Google Speech Recognition
- **Language**: English (en-US)
- **Format**: WAV/FLAC audio

### Text-to-Speech
- **Service**: Kokoro-FastAPI
- **Endpoint**: http://localhost:8880/v1/audio/speech
- **Format**: MP3 output
- **Model**: kokoro

### Example API Usage

```python
# Direct API call to Kokoro
import requests

response = requests.post(
    "http://localhost:8880/v1/audio/speech",
    json={
        "model": "kokoro",
        "voice": "af_sky",
        "input": "Hello world!",
        "response_format": "mp3"
    },
    headers={"Authorization": "Bearer not-needed"}
)

with open("output.mp3", "wb") as f:
    f.write(response.content)
```

## Security Notes

- Speech recognition uses Google's online service
- Audio data is sent to Google for processing
- TTS processing is done locally via Kokoro
- No speech data is stored permanently
- Microphone access requires user permission

## Support

For issues and questions:

1. Check the application status bar for error messages
2. Review the troubleshooting section above
3. Verify all dependencies are installed correctly
4. Test components individually (speech recognition, TTS server)
5. Check system audio and microphone settings

## Credits

- **Speech Recognition**: Google Speech Recognition API
- **Text-to-Speech**: [Kokoro-FastAPI](https://github.com/remsky/Kokoro-FastAPI)
- **Audio Processing**: PyAudio, SpeechRecognition libraries
- **Integration**: PyQt6 threading and signals