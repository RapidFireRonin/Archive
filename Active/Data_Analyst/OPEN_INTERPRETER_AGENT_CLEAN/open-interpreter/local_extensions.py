import os
import time
import pyautogui

def automate_cmd(msg):
    """
    Automates opening the command prompt and executing a sequence of commands.
    The commands should be provided in the message after a colon.
    For example:
      "automate cmd: echo Hello; dir; echo Done"
    This function opens cmd.exe, waits for it to launch, then types each command sequentially.
    """
    try:
        # Open command prompt
        os.startfile("cmd.exe")
        time.sleep(2)  # Allow time for cmd.exe to open
        
        # Extract the commands after the colon
        parts = msg.split(":", 1)
        if len(parts) < 2:
            return "No commands provided after 'automate cmd:'."
        commands_str = parts[1]
        # Split on semicolon for multiple commands
        commands = [cmd.strip() for cmd in commands_str.split(";") if cmd.strip()]
        for cmd in commands:
            pyautogui.write(cmd, interval=0.05)
            pyautogui.press("enter")
            time.sleep(1)  # Pause between commands
        return "Command sequence executed."
    except Exception as e:
        return f"Automation error: {str(e)}"

def generate_req(msg):
    """
    Generates a running requirements file that includes all required pip modules
    for the current interpreter and extension setup.
    The file will be saved as 'running_requirements.txt' in the current directory.
    """
    requirements = [
        "PyQt5>=5.15.4",
        "requests>=2.25.1",
        "packaging>=20.9",
        "rich>=9.0.0",
        "pyautogui>=0.9.53"
    ]
    try:
        with open("running_requirements.txt", "w") as f:
            for req in requirements:
                f.write(req + "\n")
        return "Running requirements file created as running_requirements.txt"
    except Exception as e:
        return f"Error generating requirements file: {str(e)}"

def register():
    """
    Registers local extension commands.
    Returns a dictionary mapping command phrases to their corresponding functions.
    """
    return {
        "automate cmd": automate_cmd,
        "generate req": generate_req
    }