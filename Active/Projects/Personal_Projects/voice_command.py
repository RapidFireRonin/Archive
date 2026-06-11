import pyaudio
import flask

app = flask(__name__)

# Audio configuration
FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 44100
CHUNK = 1024

# Initialize PyAudio
audio_interface = pyaudio.PyAudio()
stream = audio_interface.open(format=FORMAT,
                              channels=CHANNELS,
                              rate=RATE,
                              output=True,
                              frames_per_buffer=CHUNK)

@app.route('/audio', methods=['POST'])
def audio():
    data = request.data
    stream.write(data)
    return Response(status=200)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8765)
