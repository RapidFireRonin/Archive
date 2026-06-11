#!/usr/bin/env python3
"""
Test script for speech functionality in Visual Scheduler.
This script tests both speech recognition and text-to-speech capabilities.
"""

import sys
import os
import time
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTimer

# Add the project root to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'visual_scheduler'))

from speech.speech_manager import SpeechManager


def test_speech_recognition():
    """Test speech recognition functionality."""
    print("\n🎤 Testing Speech Recognition")
    print("=" * 40)
    
    speech_manager = SpeechManager()
    
    # Check if speech recognition is available
    if not speech_manager.is_speech_recognition_available():
        print("❌ Speech recognition not available")
        print("Install required packages: pip install speechrecognition pyaudio")
        return False
    
    print("✅ Speech recognition is available")
    
    # Test listening (manual test)
    print("\n📝 Manual Test: Speech Recognition")
    print("This test requires manual interaction.")
    
    test_speech = input("Do you want to test speech recognition? (y/n): ")
    if test_speech.lower() == 'y':
        print("\n🎯 Starting speech recognition test...")
        print("Speak clearly when prompted. You have 10 seconds.")
        
        def on_speech_recognized(text):
            print(f"✅ Recognized: '{text}'")
            speech_manager.cleanup()
        
        def on_speech_error(error):
            print(f"❌ Error: {error}")
            speech_manager.cleanup()
        
        # Connect signals
        speech_manager.speech_recognized.connect(on_speech_recognized)
        speech_manager.error_occurred.connect(on_speech_error)
        
        print("🔴 Listening... Speak now!")
        speech_manager.start_listening(timeout=10, phrase_time_limit=15)
        
        # Wait for result
        time.sleep(20)
    
    return True


def test_text_to_speech():
    """Test text-to-speech functionality."""
    print("\n🔊 Testing Text-to-Speech")
    print("=" * 40)
    
    speech_manager = SpeechManager()
    
    # Check if TTS is available
    if not speech_manager.is_tts_available():
        print("❌ Kokoro-FastAPI server not available")
        print("Make sure the server is running at http://localhost:8880")
        print("Run: python setup_speech.py")
        return False
    
    print("✅ Kokoro-FastAPI server is available")
    
    # Get available voices
    voices = speech_manager.get_available_voices()
    print(f"📢 Available voices: {voices}")
    
    # Test TTS
    test_tts = input("Do you want to test text-to-speech? (y/n): ")
    if test_tts.lower() == 'y':
        test_text = "Hello! This is a test of the Visual Scheduler text-to-speech system using Kokoro."
        
        print(f"\n🎯 Speaking: '{test_text}'")
        
        def on_speech_completed():
            print("✅ Speech completed successfully")
            speech_manager.cleanup()
        
        def on_speech_error(error):
            print(f"❌ TTS Error: {error}")
            speech_manager.cleanup()
        
        # Connect signals
        speech_manager.speech_completed.connect(on_speech_completed)
        speech_manager.error_occurred.connect(on_speech_error)
        
        # Start speaking
        speech_manager.speak_text(test_text)
        
        # Wait for completion
        time.sleep(10)
    
    return True


def test_integration():
    """Test integration between speech input and output."""
    print("\n🔄 Testing Speech Integration")
    print("=" * 40)
    
    speech_manager = SpeechManager()
    
    # Check both components
    sr_available = speech_manager.is_speech_recognition_available()
    tts_available = speech_manager.is_tts_available()
    
    print(f"Speech Recognition: {'✅' if sr_available else '❌'}")
    print(f"Text-to-Speech: {'✅' if tts_available else '❌'}")
    
    if not (sr_available and tts_available):
        print("⚠️  Full integration test requires both components")
        return False
    
    test_integration = input("Do you want to test full speech integration? (y/n): ")
    if test_integration.lower() == 'y':
        print("\n🎯 Integration Test:")
        print("1. Speak a calendar command")
        print("2. The system will recognize it")
        print("3. A response will be spoken back")
        
        recognized_text = ""
        
        def on_speech_recognized(text):
            nonlocal recognized_text
            recognized_text = text
            print(f"✅ Recognized: '{text}'")
            
            # Generate a response
            response = f"I heard you say: {text}. This would normally be processed by the AI agent."
            print(f"🤖 Response: {response}")
            
            # Speak the response
            speech_manager.speak_text(response)
        
        def on_speech_error(error):
            print(f"❌ Speech Error: {error}")
        
        def on_speech_completed():
            print("✅ Integration test completed")
            speech_manager.cleanup()
        
        # Connect signals
        speech_manager.speech_recognized.connect(on_speech_recognized)
        speech_manager.error_occurred.connect(on_speech_error)
        speech_manager.speech_completed.connect(on_speech_completed)
        
        print("🔴 Listening... Speak a calendar command!")
        speech_manager.start_listening(timeout=15, phrase_time_limit=20)
        
        # Wait for completion
        time.sleep(30)
    
    return True


def check_dependencies():
    """Check if all required dependencies are installed."""
    print("🔍 Checking Dependencies")
    print("=" * 40)
    
    dependencies = {
        'speechrecognition': 'Speech recognition library',
        'pyaudio': 'Audio input/output library',
        'requests': 'HTTP requests library',
        'PyQt6': 'GUI framework'
    }
    
    all_available = True
    
    for dep, description in dependencies.items():
        try:
            __import__(dep.replace('-', '_').lower())
            print(f"✅ {dep}: {description}")
        except ImportError:
            print(f"❌ {dep}: {description} - NOT INSTALLED")
            all_available = False
    
    # Check Kokoro server
    import requests
    try:
        response = requests.get("http://localhost:8880/docs", timeout=5)
        if response.status_code == 200:
            print("✅ Kokoro-FastAPI: TTS server running")
        else:
            print("❌ Kokoro-FastAPI: Server responded with error")
            all_available = False
    except:
        print("❌ Kokoro-FastAPI: Server not running at localhost:8880")
        all_available = False
    
    return all_available


def main():
    """Main test function."""
    print("🎤 Visual Scheduler Speech Testing Suite")
    print("=" * 50)
    
    # Create QApplication for Qt signals
    app = QApplication(sys.argv)
    
    try:
        # Check dependencies first
        if not check_dependencies():
            print("\n❌ Some dependencies are missing. Run setup_speech.py first.")
            return
        
        print("\n✅ All dependencies are available")
        
        # Run tests
        print("\n" + "=" * 50)
        print("Starting Speech Tests")
        print("=" * 50)
        
        # Test 1: Speech Recognition
        test_speech_recognition()
        
        # Test 2: Text-to-Speech
        test_text_to_speech()
        
        # Test 3: Integration
        test_integration()
        
        print("\n🎉 Speech testing completed!")
        print("\nNext steps:")
        print("1. If tests passed, speech functionality is ready")
        print("2. Start Visual Scheduler and use the 🎤 and 🔊 buttons")
        print("3. Report any issues with specific error messages")
        
    except KeyboardInterrupt:
        print("\n⏹️  Testing interrupted by user")
    except Exception as e:
        print(f"\n❌ Unexpected error during testing: {e}")
    finally:
        # Clean up
        app.quit()


if __name__ == "__main__":
    main()