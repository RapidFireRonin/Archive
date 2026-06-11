import ctypes

# Message for the popup
title = "HEYYYYAA this is Hooke's Law"
message = """Hooke's Law states:

F = -kx

Where:
• F = Force exerted by the spring (Newtons)
• k = Spring constant (N/m)
• x = Displacement from equilibrium position (meters)

The negative sign indicates that the force exerted by the spring 
is always opposite to the direction of displacement.

In simple terms: The force needed to extend or compress a spring 
is proportional to the distance it's stretched or compressed!"""

# Display Windows popup (MessageBox)
# MB_OK = 0, MB_ICONINFORMATION = 64
ctypes.windll.user32.MessageBoxW(0, message, title, 0x40 | 0x0)

print("Popup displayed successfully!")