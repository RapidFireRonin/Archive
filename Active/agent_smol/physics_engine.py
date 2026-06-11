import numpy as np
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from matplotlib.patches import Circle

# Physics constants - pay attention!
GRAVITY = 9.81
DAMPING = 0.85  # Energy loss on bounce
DT = 0.016  # Time step (60 FPS)

class Ball:
    def __init__(self, x, y, vx, vy, radius, color):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.radius = radius
        self.color = color
        self.mass = radius ** 2  # Mass proportional to area
        
    def update(self, width, height):
        # Apply gravity
        self.vy -= GRAVITY * DT
        
        # Update position
        self.x += self.vx * DT
        self.y += self.vy * DT
        
        # Bounce off walls
        if self.x - self.radius < 0:
            self.x = self.radius
            self.vx = abs(self.vx) * DAMPING
        elif self.x + self.radius > width:
            self.x = width - self.radius
            self.vx = -abs(self.vx) * DAMPING
            
        # Bounce off floor and ceiling
        if self.y - self.radius < 0:
            self.y = self.radius
            self.vy = abs(self.vy) * DAMPING
        elif self.y + self.radius > height:
            self.y = height - self.radius
            self.vy = -abs(self.vy) * DAMPING
    
    def collide_with(self, other):
        # Check collision
        dx = other.x - self.x
        dy = other.y - self.y
        dist = np.sqrt(dx**2 + dy**2)
        
        if dist < self.radius + other.radius:
            # Collision detected! Calculate new velocities
            angle = np.arctan2(dy, dx)
            
            # Separate balls
            overlap = self.radius + other.radius - dist
            self.x -= overlap * np.cos(angle) / 2
            self.y -= overlap * np.sin(angle) / 2
            other.x += overlap * np.cos(angle) / 2
            other.y += overlap * np.sin(angle) / 2
            
            # Elastic collision physics
            total_mass = self.mass + other.mass
            v1 = np.array([self.vx, self.vy])
            v2 = np.array([other.vx, other.vy])
            
            new_v1 = v1 - (2 * other.mass / total_mass) * np.dot(v1 - v2, np.array([dx, dy])) / dist**2 * np.array([dx, dy])
            new_v2 = v2 - (2 * self.mass / total_mass) * np.dot(v2 - v1, np.array([-dx, -dy])) / dist**2 * np.array([-dx, -dy])
            
            self.vx, self.vy = new_v1 * 0.95  # Some energy loss
            other.vx, other.vy = new_v2 * 0.95

# Create the physics world
WIDTH, HEIGHT = 100, 100

# Create some balls with random properties
np.random.seed(42)
balls = []
colors = ['red', 'blue', 'green', 'yellow', 'purple', 'orange', 'cyan', 'magenta']

for i in range(8):
    x = np.random.uniform(20, 80)
    y = np.random.uniform(50, 90)
    vx = np.random.uniform(-30, 30)
    vy = np.random.uniform(-20, 20)
    radius = np.random.uniform(3, 6)
    balls.append(Ball(x, y, vx, vy, radius, colors[i]))

# Set up the plot
fig, ax = plt.subplots(figsize=(10, 10))
ax.set_xlim(0, WIDTH)
ax.set_ylim(0, HEIGHT)
ax.set_aspect('equal')
ax.set_facecolor('#1a1a1a')
fig.patch.set_facecolor('#2a2a2a')
ax.grid(True, alpha=0.3, color='white', linestyle='--')
ax.set_title('PHYSICS ENGINE - BOUNCING BALLS\n(Close window when you\'ve had enough, ya hear?)', 
             color='white', fontsize=14, fontweight='bold')

# Create circle patches
circles = []
for ball in balls:
    circle = Circle((ball.x, ball.y), ball.radius, color=ball.color, alpha=0.8, ec='white', linewidth=2)
    ax.add_patch(circle)
    circles.append(circle)

# Add info text
info_text = ax.text(WIDTH/2, HEIGHT - 5, '', ha='center', va='top', 
                    color='white', fontsize=10, fontweight='bold')

frame_count = [0]

def update(frame):
    frame_count[0] += 1
    
    # Update all balls
    for ball in balls:
        ball.update(WIDTH, HEIGHT)
    
    # Check collisions between all pairs
    for i in range(len(balls)):
        for j in range(i + 1, len(balls)):
            balls[i].collide_with(balls[j])
    
    # Update circle positions
    for circle, ball in zip(circles, balls):
        circle.center = (ball.x, ball.y)
    
    # Update info text
    total_energy = sum(0.5 * ball.mass * (ball.vx**2 + ball.vy**2) + ball.mass * GRAVITY * ball.y for ball in balls)
    info_text.set_text(f'Frame: {frame_count[0]} | Total Energy: {total_energy:.1f} | Balls: {len(balls)}')
    
    return circles + [info_text]

# Create animation
ani = animation.FuncAnimation(fig, update, frames=None, interval=16, blit=True, repeat=True)

plt.tight_layout()
print("\n" + "="*60)
print("PHYSICS ENGINE RUNNING!")
print("="*60)
print("• Gravity: ENABLED")
print("• Collision Detection: ENABLED")
print("• Bouncing: ENABLED with damping")
print("• Close the window when you're done gawking at it!")
print("="*60 + "\n")

plt.show()