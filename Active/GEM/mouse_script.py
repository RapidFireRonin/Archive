
import pyautogui
import time
import math

print("Moving mouse in a circle 5 times...")

center_x, center_y = 500, 500  # Center of the circle
radius = 100
num_steps = 100 # How many points on the circle
num_circles = 5

for _ in range(num_circles):
    for i in range(num_steps):
        angle = 2 * math.pi * i / num_steps
        x = center_x + radius * math.cos(angle)
        y = center_y + radius * math.sin(angle)
        pyautogui.moveTo(x, y, duration=0.01) # Small duration for smooth movement
    time.sleep(0.5) # Pause between circles

print("Finished moving mouse in circles.")
