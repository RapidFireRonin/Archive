import socket
import pygame
import threading
import wave

# Audio settings
CHUNK = 1024
CHANNELS = 2  # Start with 2 channels for stereo
RATE = 44100
AUDIO_FILE = 'received_audio.wav'

def save_audio_to_file(audio_data, filename):
    with wave.open(filename, 'wb') as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(2)  # 2 bytes per sample (16-bit)
        wf.setframerate(RATE)
        wf.writeframes(audio_data)

def play_audio(audio_data):
    try:
        print(f"Attempting to play audio.")
        # Save audio data to file
        save_audio_to_file(audio_data, AUDIO_FILE)
        # Initialize pygame mixer
        pygame.mixer.init()
        # Load and play audio file
        pygame.mixer.music.load(AUDIO_FILE)
        pygame.mixer.music.play()
        while pygame.mixer.music.get_busy():
            pygame.time.Clock().tick(10)
        print("Audio playback successful.")
    except Exception as e:
        print(f"Error playing audio: {e}")

def handle_client(conn):
    audio_data = b''
    while True:
        chunk = conn.recv(4096)
        if not chunk:
            break
        audio_data += chunk
        print(f"Received chunk of length: {len(chunk)}")
    
    print(f"Total audio data received: {len(audio_data)} bytes.")
    threading.Thread(target=play_audio, args=(audio_data,)).start()

def main():
    print(f"Using {CHANNELS} channels for playback.")

    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.bind(('0.0.0.0', 12345))  # Ensure this matches the Flask server forwarding port
    server_socket.listen(5)
    
    print("Listening for incoming audio...")
    
    while True:
        client_socket, addr = server_socket.accept()
        print(f"Received connection from {addr}")
        threading.Thread(target=handle_client, args=(client_socket,)).start()

if __name__ == "__main__":
    main()
