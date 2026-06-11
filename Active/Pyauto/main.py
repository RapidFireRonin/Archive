import pyautogui
import time

# =======================
# General Functions
# =======================
print("Current mouse position:", pyautogui.position())
print("Screen size:", pyautogui.size())
print("Is (100,100) on screen?", pyautogui.onScreen(100, 100))

# =======================
# Fail-Safe Settings (for safety)
# =======================
pyautogui.FAILSAFE = True   # Move mouse to a screen corner to abort!
pyautogui.PAUSE = 0.5       # 0.5 second pause after each PyAutoGUI call

# =======================
# Mouse Control Functions
# =======================
# Absolute mouse movement
pyautogui.moveTo(100, 100, duration=1)  # Move mouse to (100,100) over 1 second

# Relative mouse movement
pyautogui.moveRel(100, 0, duration=0.5)   # Move mouse right 100 pixels relative to current position

# Mouse dragging (absolute)
pyautogui.dragTo(600, 400, duration=1, button='left')  # Drag mouse to (600,400) holding left button

# Mouse dragging (relative)
pyautogui.dragRel(50, 50, duration=0.5, button='left')   # Drag mouse 50px right and 50px down

# Mouse clicks
pyautogui.click(400, 300)         # Single left-click at (400,300)
pyautogui.doubleClick(400, 300)     # Double-click at (400,300)
pyautogui.tripleClick(400, 300)     # Triple-click at (400,300)
pyautogui.rightClick(400, 300)      # Right-click at (400,300)
pyautogui.middleClick(400, 300)     # Middle-click at (400,300)

# Mouse button down/up (simulating a click manually)
pyautogui.mouseDown(500, 500, button='left')
time.sleep(0.2)
pyautogui.mouseUp(500, 500, button='left')

# Mouse scrolling
pyautogui.scroll(10)              # Scroll up 10 "clicks"
pyautogui.hscroll(-10)            # Scroll left 10 "clicks"
pyautogui.vscroll(10)             # (Vertical scroll; scroll() is usually a wrapper for vscroll)

# =======================
# Tween / Easing Functions (print example tween values)
# =======================
print("easeInQuad at 0.5:", pyautogui.easeInQuad(0.5))
print("easeOutQuad at 0.5:", pyautogui.easeOutQuad(0.5))
print("easeInOutQuad at 0.5:", pyautogui.easeInOutQuad(0.5))
print("easeInBounce at 0.5:", pyautogui.easeInBounce(0.5))
print("easeInElastic at 0.5:", pyautogui.easeInElastic(0.5))

# =======================
# Keyboard Control Functions
# =======================
pyautogui.write("Hello, world!", interval=0.1)  # Type out the string with 0.1 sec delay between characters
pyautogui.press("enter")                         # Press the Enter key
pyautogui.keyDown("shift")                       # Hold down Shift
time.sleep(0.2)
pyautogui.keyUp("shift")                         # Release Shift
pyautogui.hotkey('ctrl', 'c')                    # Simulate CTRL+C (copy)
# Using the hold() context manager to simulate holding a key:
with pyautogui.hold("shift"):
    pyautogui.press("left")                      # Simulate Shift+Left Arrow
print("List of available keys:", pyautogui.KEYBOARD_KEYS)

# =======================
# Message Box Functions
# =======================
pyautogui.alert("This is an alert!")             # Shows an alert box with an OK button
response = pyautogui.confirm("Do you want to continue?")  # Shows OK/Cancel box; returns the button text
print("User response from confirm:", response)
user_input = pyautogui.prompt("Enter your name:")  # Prompts for text input; returns the entered string
print("User entered:", user_input)
pwd = pyautogui.password("Enter your password:")   # Prompts for password input (masked)
print("Password entered (not shown):", pwd)

# =======================
# Screenshot and Image Recognition Functions
# =======================
# Taking a full screenshot and saving to a file
screenshot = pyautogui.screenshot()
screenshot.save("screenshot.png")

# The following functions require an image file (e.g., "button.png") on your screen.
# They may return None if the image is not found.
# Uncomment these lines if you have a valid image to search for.
# box = pyautogui.locateOnScreen("button.png", confidence=0.8)
# print("Found image box:", box)
# center = pyautogui.locateCenterOnScreen("button.png", confidence=0.8)
# print("Found image center:", center)

# Using locate within a larger image (example, commented out)
# needle_box = pyautogui.locate("needle.png", "haystack.png")
# print("Found needle in haystack:", needle_box)

# Using center() helper on a manually defined box
center_point = pyautogui.center((100, 200, 50, 50))
print("Center of box (100,200,50,50):", center_point)

# Getting pixel color and matching
pixel_color = pyautogui.pixel(150, 150)
print("Pixel color at (150,150):", pixel_color)
match = pyautogui.pixelMatchesColor(150, 150, (255, 255, 255), tolerance=10)
print("Does pixel at (150,150) match (255,255,255)?", match)

# =======================
# End of Script
# =======================
print("PyAutoGUI function examples complete.")
