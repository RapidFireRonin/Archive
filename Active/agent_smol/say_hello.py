import platform
import subprocess

def say_hello():
    text = "HELLO!"
    system = platform.system()
    
    if system == "Darwin":  # macOS
        subprocess.run(["say", text])
    elif system == "Linux":
        # Try espeak first, then festival
        try:
            subprocess.run(["espeak", text])
        except FileNotFoundError:
            try:
                subprocess.run(["festival", "--tts"], input=text.encode())
            except FileNotFoundError:
                print("Neither espeak nor festival found. Installing espeak...")
                subprocess.run(["sudo", "apt-get", "install", "-y", "espeak"])
                subprocess.run(["espeak", text])
    elif system == "Windows":
        # Use PowerShell for Windows
        ps_command = f'Add-Type -AssemblyName System.Speech; (New-Object System.Speech.Synthesis.SpeechSynthesizer).Speak("{text}")'
        subprocess.run(["powershell", "-Command", ps_command])
    
    return f"Successfully said: {text}"

result = say_hello()
print(result)