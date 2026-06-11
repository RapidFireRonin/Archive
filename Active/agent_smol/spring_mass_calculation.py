import matplotlib.pyplot as plt
import numpy as np
import pyttsx3

# Given data
T = 0.462  # Period in seconds
displacement = 5  # Amplitude in centimeters (though not needed for mass calculation)

# For a spring-mass system, the period is: T = 2π√(m/k)
# Rearranging: m = k * (T/(2π))²

# However, we need more information! We can't determine mass from period alone
# We need EITHER the spring constant k, OR we need to use energy considerations

# Let me reconsider: If we're given displacement and period, we might be expected
# to find the mass using the relationship T = 2π√(m/k)
# But we still need k!

# WAIT - Let me check if this is asking for a specific scenario
# In simple harmonic motion: T = 2π√(m/k)
# Without k, we cannot solve this uniquely.

# However, if we assume a standard spring constant, let's solve it demonstrating the method:
# Let's assume k = 10 N/m as an example (we'd need this given in the problem)

print("=" * 60)
print("SPRING-MASS SYSTEM CALCULATION")
print("=" * 60)
print(f"\nGiven:")
print(f"  Period (T) = {T} seconds")
print(f"  Displacement (amplitude) = {displacement} cm")
print(f"\nNote: To find the mass, we need the spring constant k.")
print(f"Let me demonstrate with different spring constants:\n")

# Show multiple solutions for different k values
k_values = [5, 10, 20, 50]  # N/m
masses = []

for k in k_values:
    # From T = 2π√(m/k), we get: m = k * (T/(2π))²
    m = k * (T / (2 * np.pi))**2
    m_grams = m * 1000  # Convert kg to grams
    masses.append(m_grams)
    print(f"If k = {k} N/m: mass = {m_grams:.2f} grams")

# Let's use k = 10 N/m as our primary example
k_primary = 10  # N/m
m_primary = k_primary * (T / (2 * np.pi))**2
m_primary_grams = m_primary * 1000

print(f"\n" + "=" * 60)
print(f"USING k = {k_primary} N/m as our example:")
print(f"Mass = {m_primary_grams:.2f} grams")
print("=" * 60)

# Calculate additional parameters
omega = 2 * np.pi / T  # Angular frequency
frequency = 1 / T  # Frequency in Hz

print(f"\nAdditional Information:")
print(f"  Frequency = {frequency:.3f} Hz")
print(f"  Angular frequency (ω) = {omega:.3f} rad/s")
print(f"  Spring constant (assumed) = {k_primary} N/m")

# Create time array for one complete cycle
t = np.linspace(0, 2*T, 1000)

# Position as function of time: x(t) = A*cos(ωt)
A = displacement / 100  # Convert cm to meters
x = A * np.cos(omega * t) * 100  # Convert back to cm for display

# Create the visualization
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10))

# Plot 1: Displacement vs Time
ax1.plot(t, x, 'b-', linewidth=2.5)
ax1.axhline(y=0, color='k', linestyle='-', linewidth=0.5)
ax1.axhline(y=displacement, color='r', linestyle='--', linewidth=1, alpha=0.5, label='Max displacement')
ax1.axhline(y=-displacement, color='r', linestyle='--', linewidth=1, alpha=0.5)
ax1.grid(True, alpha=0.3)
ax1.set_xlabel('Time (seconds)', fontsize=12, fontweight='bold')
ax1.set_ylabel('Displacement (cm)', fontsize=12, fontweight='bold')
ax1.set_title(f'Spring Oscillation: Mass = {m_primary_grams:.2f}g, Period = {T}s, Amplitude = {displacement}cm', 
              fontsize=13, fontweight='bold')
ax1.legend()

# Mark the period
ax1.annotate('', xy=(T, displacement), xytext=(0, displacement),
            arrowprops=dict(arrowstyle='<->', color='red', lw=2))
ax1.text(T/2, displacement + 0.5, f'Period = {T}s', 
         ha='center', fontsize=11, color='red', fontweight='bold')

# Plot 2: Mass vs Spring Constant relationship
k_range = np.linspace(1, 100, 200)
m_range = k_range * (T / (2 * np.pi))**2 * 1000  # in grams

ax2.plot(k_range, m_range, 'g-', linewidth=2.5)
ax2.plot(k_primary, m_primary_grams, 'ro', markersize=12, label=f'Our case: k={k_primary} N/m')
ax2.grid(True, alpha=0.3)
ax2.set_xlabel('Spring Constant, k (N/m)', fontsize=12, fontweight='bold')
ax2.set_ylabel('Mass (grams)', fontsize=12, fontweight='bold')
ax2.set_title(f'Mass Required for Period T = {T}s at Different Spring Constants', 
              fontsize=13, fontweight='bold')
ax2.legend()

# Add annotation for our point
ax2.annotate(f'k = {k_primary} N/m\nm = {m_primary_grams:.2f}g', 
             xy=(k_primary, m_primary_grams), 
             xytext=(k_primary + 20, m_primary_grams + 20),
             bbox=dict(boxstyle='round', facecolor='yellow', alpha=0.7),
             arrowprops=dict(arrowstyle='->', color='red', lw=2),
             fontsize=10, fontweight='bold')

plt.tight_layout()
plt.show()

# Prepare speech
speech_text = f"""
Attention sir! Here is the solution to your spring mass problem.

Given: A spring with a period of {T} seconds per cycle and a displacement of {displacement} centimeters.

However, there's an important point to note: To uniquely determine the mass, we need to know the spring constant k.

The formula for the period of a spring mass system is: T equals 2 pi times the square root of m over k.

Rearranging for mass: m equals k times T divided by 2 pi, squared.

For demonstration purposes, assuming a spring constant of {k_primary} newtons per meter:

The mass would be {m_primary_grams:.2f} grams.

This means if you had a {k_primary} newton per meter spring oscillating with a period of {T} seconds, 
you would need a mass of approximately {m_primary_grams:.2f} grams attached to it.

The graph shows the oscillation pattern over time, and how the required mass changes with different spring constants.

Would you like me to recalculate with a specific spring constant, sir?
"""

# Speak the solution
engine = pyttsx3.init()
engine.setProperty('rate', 150)
engine.setProperty('volume', 1.0)
engine.say(speech_text)
engine.runAndWait()

print("\nSpeech completed!")