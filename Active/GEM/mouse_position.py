
Write-Output "##active_line3##"
import pyautogui
Write-Output "##active_line4##"
import time
Write-Output "##active_line5##"
Write-Output "##active_line6##"
print("Moving mouse to (100, 100) and clicking...")
Write-Output "##active_line7##"
pyautogui.click(100, 100)
Write-Output "##active_line8##"
time.sleep(1) # Give it a second to register
Write-Output "##active_line9##"
print("Current mouse position:", pyautogui.position())
Write-Output "##active_line10##"

