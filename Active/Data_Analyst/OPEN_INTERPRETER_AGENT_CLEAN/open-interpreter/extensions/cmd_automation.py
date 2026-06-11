import os
import time
import pyautogui

def automate_cmd(msg):
    """
    Automates opening the command prompt and executing a sequence of commands.
    The commands should be provided in the message separated by ';'.
    For example: "echo Hello; dir; echo Done"
    """
    try:
        # Open command prompt
        os.startfile("cmd.exe")
        time.sleep(2)  # Allow time for cmd.exe to open
        
        # Split the message into separate commands by ';'
        commands = msg.split(";")
        for cmd in commands:
            cmd = cmd.strip()
            if cmd:
                pyautogui.write(cmd, interval=0.05)
                pyautogui.press("enter")
                time.sleep(1)  # Wait a bit before the next command
        return "Command sequence executed."
    except Exception as e:
        return f"Automation error: {str(e)}"

def generate_req(msg):
    """
    Generates a running requirements file including all necessary pip install modules.
    The generated file will be saved as 'running_requirements.txt' one level above the extensions folder.
    """
    requirements = [
        "PyQt5>=5.15.4",
        "requests>=2.25.1",
        "packaging>=20.9",
        "rich>=9.0.0",
        "pyautogui>=0.9.53"
    ]
    # Determine the path relative to the extensions folder
    file_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "running_requirements.txt")
    try:
        with open(file_path, "w") as f:
            for req in requirements:
                f.write(req + "\n")
        return f"Running requirements file created at: {file_path}"
    except Exception as e:
        return f"Error generating requirements file: {str(e)}"

def register():
    return {
        "automate cmd": automate_cmd,
        "generate req": generate_req
    }