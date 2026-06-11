import matplotlib.pyplot as plt
import numpy as np

# Create displacement values (x) from -10 to 10 cm
x = np.linspace(-10, 10, 100)

# Different spring constants (N/m)
k1 = 50   # Soft spring
k2 = 100  # Medium spring
k3 = 200  # Stiff spring

# Calculate force using Hooke's Law: F = -kx
F1 = -k1 * x
F2 = -k2 * x
F3 = -k3 * x

# Create the plot
plt.figure(figsize=(10, 7))
plt.plot(x, F1, 'b-', linewidth=2, label=f'k = {k1} N/m (Soft Spring)')
plt.plot(x, F2, 'g-', linewidth=2, label=f'k = {k2} N/m (Medium Spring)')
plt.plot(x, F3, 'r-', linewidth=2, label=f'k = {k3} N/m (Stiff Spring)')

# Add grid
plt.grid(True, alpha=0.3)

# Add labels and title
plt.xlabel('Displacement, x (cm)', fontsize=12, fontweight='bold')
plt.ylabel('Force, F (N)', fontsize=12, fontweight='bold')
plt.title("Hooke's Law: F = -kx\nForce vs Displacement for Different Spring Constants", 
          fontsize=14, fontweight='bold')

# Add legend
plt.legend(fontsize=10, loc='upper left')

# Add reference lines at origin
plt.axhline(y=0, color='k', linestyle='-', linewidth=0.5)
plt.axvline(x=0, color='k', linestyle='-', linewidth=0.5)

# Add annotations
plt.annotate('Spring pulls back\n(restoring force)', 
             xy=(5, -500), fontsize=10, 
             bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
plt.annotate('Spring pushes back\n(restoring force)', 
             xy=(-7, 500), fontsize=10,
             bbox=dict(boxstyle='round', facecolor='lightblue', alpha=0.5))

plt.tight_layout()
plt.show()

print("Graph displayed successfully!")