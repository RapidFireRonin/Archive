import pyautogui
import os

def take_better_screenshot():
    """Takes a screenshot and saves it as 'debug_screen.png'."""
    path = "debug_screen.png"
    pyautogui.screenshot(path)
    return f"Screenshot saved to {path}"
