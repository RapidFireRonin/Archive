#!/usr/bin/env python3
"""
Kokoro TTS Installation Script

This script installs the Kokoro TTS library and its dependencies for the Visual Scheduler.
"""

import subprocess
import sys
import os

def run_command(command):
    """Run a command and return success status."""
    try:
        print(f"Running: {' '.join(command)}")
        result = subprocess.run(command, check=True, capture_output=True, text=True)
        print(f"✓ Success: {' '.join(command)}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ Error running {' '.join(command)}:")
        print(f"  Return code: {e.returncode}")
        print(f"  Error output: {e.stderr}")
        return False
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
        return False

def check_package_installed(package_name):
    """Check if a package is already installed."""
    try:
        __import__(package_name)
        return True
    except ImportError:
        return False

def main():
    print("Kokoro TTS Installation Script")
    print("=" * 40)
    
    # Check Python version
    if sys.version_info < (3, 8):
        print("✗ Error: Python 3.8 or higher is required")
        return False
    
    print(f"✓ Python version: {sys.version}")
    
    # List of packages to install
    packages = [
        ("numpy", "numpy"),
        ("soundfile", "soundfile"),
        ("kokoro", "kokoro")
    ]
    
    success_count = 0
    
    for import_name, package_name in packages:
        print(f"\nChecking {package_name}...")
        
        if check_package_installed(import_name):
            print(f"✓ {package_name} is already installed")
            success_count += 1
        else:
            print(f"Installing {package_name}...")
            if run_command([sys.executable, "-m", "pip", "install", package_name]):
                success_count += 1
            else:
                print(f"✗ Failed to install {package_name}")
    
    print("\n" + "=" * 40)
    print(f"Installation Summary: {success_count}/{len(packages)} packages successful")
    
    if success_count == len(packages):
        print("✓ All packages installed successfully!")
        print("\nYou can now use voice output in the Visual Scheduler.")
        print("The application will automatically use the Kokoro library for text-to-speech.")
        return True
    else:
        print("✗ Some packages failed to install.")
        print("\nTroubleshooting:")
        print("1. Make sure you have an internet connection")
        print("2. Try running: pip install --upgrade pip")
        print("3. On Windows, you might need Visual Studio Build Tools")
        print("4. Try installing packages individually: pip install numpy soundfile kokoro")
        return False

if __name__ == "__main__":
    try:
        success = main()
        if not success:
            sys.exit(1)
    except KeyboardInterrupt:
        print("\n\nInstallation cancelled by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\nUnexpected error: {e}")
        sys.exit(1)