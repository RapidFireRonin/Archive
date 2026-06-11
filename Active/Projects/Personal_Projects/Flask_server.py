from flask import Flask, request
import socket
import threading

app = Flask(__name__)

# Windows PC IP and port
WINDOWS_PC_IP = '192.168.1.152'  # Replace with your Windows PC's IP
WINDOWS_PC_PORT = 12345  # Ensure this matches the client script

def forward_audio_to_windows(audio_data):
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.connect((WINDOWS_PC_IP, WINDOWS_PC_PORT))
            s.sendall(audio_data)
        print("Audio data forwarded successfully.")
    except Exception as e:
        print(f"Error forwarding audio: {e}")

@app.route('/audio', methods=['POST'])
def receive_audio():
    audio_data = request.data  # Receive raw audio data
    print(f"Received audio data of length: {len(audio_data)}")
    
    # Forward audio data to Windows client in a separate thread
    threading.Thread(target=forward_audio_to_windows, args=(audio_data,)).start()
    
    return 'OK'

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)  # Running without SSL for now
