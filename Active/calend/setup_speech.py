#!/usr/bin/env python3
"""
Setup script for speech functionality in Visual Scheduler.
This script helps users set up the Kokoro-FastAPI server for text-to-speech.
"""

import os
import sys
import subprocess
import requests
from pathlib import Path


def check_uv_installed():
    """Check if astral-uv is installed."""
    try:
        result = subprocess.run(['uv', '--version'], capture_output=True, text=True)
        return result.returncode == 0
    except FileNotFoundError:
        return False


def install_uv():
    """Install astral-uv."""
    print("Installing astral-uv...")
    try:
        if os.name == 'nt':  # Windows
            subprocess.run(['powershell', '-c', 'irm https://astral.sh/uv/install.ps1 | iex'], check=True)
        else:  # macOS/Linux
            subprocess.run(['curl', '-LsSf', 'https://astral.sh/uv/install.sh', '|', 'sh'], check=True)
        print("✅ astral-uv installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install astral-uv: {e}")
        return False


def check_espeak_installed():
    """Check if espeak-ng is installed."""
    try:
        result = subprocess.run(['espeak', '--version'], capture_output=True, text=True)
        return result.returncode == 0
    except FileNotFoundError:
        return False


def install_espeak():
    """Install espeak-ng."""
    print("Installing espeak-ng...")
    try:
        if os.name == 'nt':  # Windows
            print("Please download and install espeak-ng from:")
            print("https://github.com/espeak-ng/espeak-ng/releases")
            print("Or use chocolatey: choco install espeak")
        elif sys.platform == 'darwin':  # macOS
            subprocess.run(['brew', 'install', 'espeak-ng'], check=True)
        else:  # Linux
            subprocess.run(['sudo', 'apt-get', 'install', '-y', 'espeak-ng'], check=True)
        print("✅ espeak-ng installation initiated")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install espeak-ng: {e}")
        return False


def clone_kokoro_repo():
    """Clone the Kokoro-FastAPI repository."""
    repo_url = "https://github.com/remsky/Kokoro-FastAPI.git"
    target_dir = "Kokoro-FastAPI"
    
    if os.path.exists(target_dir):
        print(f"✅ {target_dir} already exists")
        return True
    
    print(f"Cloning {repo_url}...")
    try:
        subprocess.run(['git', 'clone', repo_url], check=True)
        print(f"✅ Successfully cloned {target_dir}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to clone repository: {e}")
        return False


def setup_kokoro():
    """Set up Kokoro-FastAPI."""
    kokoro_dir = "Kokoro-FastAPI"
    
    if not os.path.exists(kokoro_dir):
        print(f"❌ {kokoro_dir} directory not found")
        return False
    
    print(f"Setting up Kokoro-FastAPI in {kokoro_dir}...")
    
    try:
        os.chdir(kokoro_dir)
        
        # Run model download script if it exists
        if os.path.exists("download_models.py"):
            print("Downloading models...")
            subprocess.run([sys.executable, "download_models.py"], check=True)
        
        print("✅ Kokoro-FastAPI setup completed")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to setup Kokoro-FastAPI: {e}")
        return False
    finally:
        os.chdir("..")


def check_kokoro_server():
    """Check if Kokoro-FastAPI server is running."""
    try:
        response = requests.get("http://localhost:8880/docs", timeout=5)
        return response.status_code == 200
    except:
        return False


def start_kokoro_server():
    """Start the Kokoro-FastAPI server."""
    kokoro_dir = "Kokoro-FastAPI"
    
    if not os.path.exists(kokoro_dir):
        print(f"❌ {kokoro_dir} directory not found")
        return False
    
    print("Starting Kokoro-FastAPI server...")
    
    try:
        os.chdir(kokoro_dir)
        
        if os.name == 'nt':  # Windows
            if os.path.exists("start-cpu.ps1"):
                print("Starting with PowerShell script...")
                subprocess.Popen(['powershell', '-ExecutionPolicy', 'Bypass', '-File', 'start-cpu.ps1'])
            else:
                print("Starting with UV directly...")
                subprocess.Popen(['uv', 'run', 'main.py'])
        else:  # macOS/Linux
            if os.path.exists("start-cpu.sh"):
                print("Starting with shell script...")
                subprocess.Popen(['./start-cpu.sh'])
            else:
                print("Starting with UV directly...")
                subprocess.Popen(['uv', 'run', 'main.py'])
        
        print("✅ Kokoro-FastAPI server started")
        print("🌐 Server will be available at: http://localhost:8880")
        print("📚 API Documentation: http://localhost:8880/docs")
        print("🎵 Web Interface: http://localhost:8880/web")
        
        return True
        
    except Exception as e:
        print(f"❌ Failed to start Kokoro-FastAPI server: {e}")
        return False
    finally:
        os.chdir("..")


def install_speech_dependencies():
    """Install speech recognition dependencies."""
    print("Installing speech recognition dependencies...")
    
    dependencies = ['speechrecognition', 'pyaudio', 'requests']
    
    for dep in dependencies:
        try:
            print(f"Installing {dep}...")
            subprocess.run([sys.executable, '-m', 'pip', 'install', dep], check=True)
            print(f"✅ {dep} installed successfully")
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to install {dep}: {e}")
            if dep == 'pyaudio':
                print("💡 PyAudio installation tips:")
                print("   Windows: pip install pipwin && pipwin install pyaudio")
                print("   macOS: brew install portaudio && pip install pyaudio")
                print("   Linux: sudo apt-get install portaudio19-dev && pip install pyaudio")
            return False
    
    return True


def main():
    """Main setup function."""
    print("🎤 Visual Scheduler Speech Setup")
    print("=" * 40)
    
    # Check and install dependencies
    print("\n1. Checking dependencies...")
    
    # Check UV
    if not check_uv_installed():
        print("❌ astral-uv not found")
        if input("Install astral-uv? (y/n): ").lower() == 'y':
            if not install_uv():
                print("❌ Setup failed: Could not install astral-uv")
                return
        else:
            print("❌ Setup cancelled: astral-uv is required")
            return
    else:
        print("✅ astral-uv is installed")
    
    # Check espeak-ng
    if not check_espeak_installed():
        print("⚠️  espeak-ng not found (optional but recommended)")
        if input("Install espeak-ng? (y/n): ").lower() == 'y':
            install_espeak()
    else:
        print("✅ espeak-ng is installed")
    
    # Install Python speech dependencies
    print("\n2. Installing Python speech dependencies...")
    if not install_speech_dependencies():
        print("❌ Setup failed: Could not install speech dependencies")
        return
    
    # Clone Kokoro repository
    print("\n3. Setting up Kokoro-FastAPI...")
    if not clone_kokoro_repo():
        print("❌ Setup failed: Could not clone Kokoro-FastAPI")
        return
    
    # Setup Kokoro
    if not setup_kokoro():
        print("❌ Setup failed: Could not setup Kokoro-FastAPI")
        return
    
    # Check if server is already running
    print("\n4. Checking Kokoro-FastAPI server...")
    if check_kokoro_server():
        print("✅ Kokoro-FastAPI server is already running")
    else:
        print("❌ Kokoro-FastAPI server is not running")
        if input("Start Kokoro-FastAPI server now? (y/n): ").lower() == 'y':
            start_kokoro_server()
            print("\n⏳ Waiting for server to start...")
            import time
            time.sleep(10)
            
            if check_kokoro_server():
                print("✅ Kokoro-FastAPI server is now running")
            else:
                print("⚠️  Server may still be starting. Check http://localhost:8880 manually.")
    
    print("\n🎉 Speech setup completed!")
    print("\nNext steps:")
    print("1. Make sure Kokoro-FastAPI server is running at http://localhost:8880")
    print("2. Start Visual Scheduler")
    print("3. Use the 🎤 button for voice input")
    print("4. Use the 🔊 button for voice output")
    print("\nTroubleshooting:")
    print("• If voice input doesn't work, check microphone permissions")
    print("• If voice output doesn't work, ensure Kokoro server is running")
    print("• Check the application status bar for error messages")


if __name__ == "__main__":
    main()