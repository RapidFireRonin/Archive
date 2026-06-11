import pyttsx3

# Initialize the text-to-speech engine
engine = pyttsx3.init()

# Set properties (optional)
engine.setProperty('rate', 150)  # Speed of speech
engine.setProperty('volume', 1.0)  # Volume (0.0 to 1.0)

# The speech text
speech_text = """
Hooke's Law is a fundamental principle in physics discovered by Robert Hooke in 1660. 
It describes the behavior of elastic materials, particularly springs.

The law states: F equals negative k x.

Here's what it means:
F is the force exerted by the spring.
k is the spring constant, a measure of how stiff the spring is. The higher the value, the stiffer the spring.
x is the displacement, or how far you've stretched or compressed the spring from its natural resting position.

The negative sign is crucial. It tells us that the spring always pushes or pulls back in the opposite direction to the displacement. 
So if you pull a spring to the right, it pulls back to the left. If you compress it, it pushes back out.

In simple terms: The more you stretch or compress a spring, the harder it fights back, and it always wants to return to its original position!

This law applies to many elastic materials within their elastic limit, such as rubber bands, springs, and even atomic bonds in materials!
"""

# Speak the text
engine.say(speech_text)
engine.runAndWait()

print("Speech completed!")