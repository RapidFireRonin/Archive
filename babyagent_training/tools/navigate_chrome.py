import pyautogui
import time
import subprocess

# Give user time to see what's happening
print("Starting automation in 3 seconds...")
time.sleep(3)

# Open Chrome using Windows Run dialog
print("Opening Chrome...")
pyautogui.press('win')
time.sleep(1)
pyautogui.write('chrome', interval=0.1)
time.sleep(1)
pyautogui.press('enter')
time.sleep(3)  # Wait for Chrome to open

# Navigate to Wikipedia
print("Navigating to Wikipedia...")
pyautogui.write('wikipedia.org', interval=0.1)
time.sleep(0.5)
pyautogui.press('enter')
time.sleep(4)  # Wait for Wikipedia to load

# Search for Indiana Jones
print("Searching for Indiana Jones...")
# Click on the search box (usually in the upper right area)
# We'll use Tab to navigate to search box more reliably
pyautogui.press('tab')
time.sleep(0.5)
pyautogui.press('tab')
time.sleep(0.5)

# Type Indiana Jones in search
pyautogui.write('Indiana Jones', interval=0.1)
time.sleep(1)
pyautogui.press('enter')
time.sleep(3)  # Wait for the page to load

print("Navigation complete! You should now be on the Indiana Jones Wikipedia page.")