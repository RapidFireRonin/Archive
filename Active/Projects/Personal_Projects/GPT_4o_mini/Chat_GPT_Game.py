import pybullet as p
import pybullet_data
import time
import math

# Initialize physics simulation in GUI mode
physicsClient = p.connect(p.GUI)
p.setAdditionalSearchPath(pybullet_data.getDataPath())

# Disable default GUI elements and keyboard shortcuts
p.configureDebugVisualizer(p.COV_ENABLE_GUI, 0)
p.configureDebugVisualizer(p.COV_ENABLE_SHADOWS, 0)
p.configureDebugVisualizer(p.COV_ENABLE_KEYBOARD_SHORTCUTS, 0)

# Set gravity and simulation parameters
p.setGravity(0, 0, -9.81)
p.setPhysicsEngineParameter(fixedTimeStep=1 / 240, numSolverIterations=10)

# Initialize camera variables
camera_distance = 20
camera_yaw = 45
camera_pitch = -30
camera_target = [0, 0, 1]

def update_camera():
    p.resetDebugVisualizerCamera(
        cameraDistance=camera_distance,
        cameraYaw=camera_yaw,
        cameraPitch=camera_pitch,
        cameraTargetPosition=camera_target,
    )

# Set the initial camera position
update_camera()

# Create ground plane
planeId = p.createCollisionShape(p.GEOM_PLANE)
ground = p.createMultiBody(0, planeId)
p.changeVisualShape(ground, -1, rgbaColor=[0.5, 0.8, 0.5, 1])  # Green ground

# Create player (a sphere)
player_radius = 0.5
player_mass = 5
player_start_pos = [0, 0, player_radius + 0.1]
player_collision = p.createCollisionShape(p.GEOM_SPHERE, radius=player_radius)
player_visual = p.createVisualShape(
    p.GEOM_SPHERE, radius=player_radius, rgbaColor=[0, 0, 1, 1]
)
player = p.createMultiBody(
    player_mass, player_collision, player_visual, player_start_pos
)
p.changeDynamics(
    player, -1,
    lateralFriction=1.0,        # Reduced for smoother rolling
    rollingFriction=0.01,      # Reduced rolling friction
    spinningFriction=0.01,     # Reduced spinning aaaaaaaaaaaaaaaaafriction
    linearDamping=0.05,          # Reduced linear damping
    angularDamping=0.05          # Reduced angular damping
)

# Function to create boxes (used for obstacles and structures)
def create_box(position, half_extents, mass, color):
    collision_shape = p.createCollisionShape(p.GEOM_BOX, halfExtents=half_extents)
    visual_shape = p.createVisualShape(
        p.GEOM_BOX, halfExtents=half_extents, rgbaColor=color
    )
    box = p.createMultiBody(mass, collision_shape, visual_shape, position)
    return box

# Create obstacles
obstacles = []
for i in range(5):
    obstacle_pos = [i * 3 - 6, 5, 1]
    obstacle_collision = p.createCollisionShape(p.GEOM_SPHERE, radius=0.5)
    obstacle_visual = p.createVisualShape(
        p.GEOM_SPHERE, radius=0.5, rgbaColor=[1, 0, 1, 1]
    )
    obstacle = p.createMultiBody(
        1, obstacle_collision, obstacle_visual, obstacle_pos
    )
    obstacles.append(obstacle)
    # Set initial velocity
    p.resetBaseVelocity(obstacle, linearVelocity=[0, -2, 0])

# Create a simplified structure to hold the green ball
structure_blocks = []
block_half_extents = [2, 2, 0.5]
block_positions = [
    [10, 0, block_half_extents[2]],
    [10, 0, block_half_extents[2] * 3],
    [10, 0, block_half_extents[2] * 5],
]

for pos in block_positions:
    block = create_box(pos, block_half_extents, mass=0, color=[0.7, 0.7, 0.7, 1])
    structure_blocks.append(block)

# Place the green ball on top of the structure
goal_radius = 1
goal_mass = 0  # Static object
goal_position = [10, 0, block_positions[-1][2] + goal_radius + 0.1]
goal_collision = p.createCollisionShape(p.GEOM_SPHERE, radius=goal_radius)
goal_visual = p.createVisualShape(
    p.GEOM_SPHERE, radius=goal_radius, rgbaColor=[0, 1, 0, 1]
)
goal = p.createMultiBody(goal_mass, goal_collision, goal_visual, goal_position)

# Game variables
game_over = False
win = False
score = 0
jump_cooldown = 0

# Special abilities cooldowns
dash_cooldown = 0
shockwave_cooldown = 0

# Keyboard input mapping
keys = {}

# Function to read keyboard events
def read_keyboard_events():
    global keys
    events = p.getKeyboardEvents()
    keys = {}
    for k, v in events.items():
        if v & p.KEY_IS_DOWN:
            keys[k] = True
        else:
            keys[k] = False

# Main game loop
while not game_over:
    read_keyboard_events()

    # Update player's position at the start of the loop
    player_pos, _ = p.getBasePositionAndOrientation(player)

    # Handle camera controls using keyboard
    # Rotate camera with arrow keys
    if keys.get(p.B3G_LEFT_ARROW, False):
        camera_yaw -= 1
    if keys.get(p.B3G_RIGHT_ARROW, False):
        camera_yaw += 1
    if keys.get(p.B3G_UP_ARROW, False):
        camera_pitch = max(-89, camera_pitch - 1)
    if keys.get(p.B3G_DOWN_ARROW, False):
        camera_pitch = min(89, camera_pitch + 1)
    # Zoom in/out with page up/down
    if keys.get(p.B3G_PAGE_UP, False):
        camera_distance = max(5, camera_distance - 0.5)
    if keys.get(p.B3G_PAGE_DOWN, False):
        camera_distance = min(50, camera_distance + 0.5)
    update_camera()

    # Handle player movement using torque for smooth rolling
    torque = [0, 0, 0]
    torque_strength = 2000.0  # Quadrupled from 40.0 for much faster movement

    # Corrected WASD mapping:
    # 'W' - Forward (positive Y)
    # 'S' - Backward (negative Y)
    # 'A' - Left (negative X)
    # 'D' - Right (positive X)

    if keys.get(ord('w'), False):
        torque[1] += torque_strength  # Roll forward (positive Y torque)
    if keys.get(ord('s'), False):
        torque[1] -= torque_strength  # Roll backward (negative Y torque)
    if keys.get(ord('a'), False):
        torque[0] -= torque_strength  # Roll left (negative X torque)
    if keys.get(ord('d'), False):
        torque[0] += torque_strength  # Roll right (positive X torque)

    # Debug: Print the torque being applied
    print(f"Applying torque: {torque}")

    # Apply external torque to the player sphere in LINK_FRAME for better control
    p.applyExternalTorque(player, -1, torque, p.LINK_FRAME)

    # Jump action
    if keys.get(p.B3G_SPACE, False) and jump_cooldown <= 0:
        # Ray test to check if player is on the ground
        ray_start = [player_pos[0], player_pos[1], player_pos[2]]
        ray_end = [player_pos[0], player_pos[1], player_pos[2] - 1]
        ray_result = p.rayTest(ray_start, ray_end)
        if ray_result[0][0] != -1:
            # Ground detected below player
            p.applyExternalForce(
                player, -1, [0, 0, 16000], [0, 0, 0], p.LINK_FRAME
            )  # Doubled jump force again to 16000
            jump_cooldown = 0.5  # Cooldown in seconds
            print("Jump triggered!")

    # Dash ability (E key)
    if keys.get(ord('e'), False) and dash_cooldown <= 0:
        # Apply a sudden force in the current movement direction
        dash_force = 6000  # Doubled from 3000 to 6000 for better effect
        direction = [0, 0, 0]
        if keys.get(ord('w'), False):
            direction[1] += 1
        if keys.get(ord('s'), False):
            direction[1] -= 1
        if keys.get(ord('a'), False):
            direction[0] -= 1
        if keys.get(ord('d'), False):
            direction[0] += 1
        norm = math.sqrt(sum([d ** 2 for d in direction]))
        if norm > 0:
            direction = [d / norm for d in direction]
            force_vec = [d * dash_force for d in direction]
            p.applyExternalForce(player, -1, force_vec, [0, 0, 0], p.LINK_FRAME)
            dash_cooldown = 5  # 5 seconds cooldown
            print(f"Dash triggered with force: {force_vec}")

    # Shockwave ability (Q key)
    if keys.get(ord('q'), False) and shockwave_cooldown <= 0:
        # Apply an outward force to nearby objects
        shockwave_radius = 5
        shockwave_force = 10000  # Doubled from 3000 to 6000
        for obj in obstacles:
            obj_pos, _ = p.getBasePositionAndOrientation(obj)
            distance = math.sqrt(
                (player_pos[0] - obj_pos[0]) ** 2
                + (player_pos[1] - obj_pos[1]) ** 2
                + (player_pos[2] - obj_pos[2]) ** 2
            )
            if distance < shockwave_radius:
                direction = [
                    obj_pos[0] - player_pos[0],
                    obj_pos[1] - player_pos[1],
                    obj_pos[2] - player_pos[2],
                ]
                norm = math.sqrt(sum([d ** 2 for d in direction]))
                if norm > 0:
                    direction = [d / norm for d in direction]
                    force_vec = [d * shockwave_force for d in direction]
                    p.applyExternalForce(obj, -1, force_vec, [0, 0, 0], p.LINK_FRAME)
                    print(f"Applied shockwave force to object {obj}: {force_vec}")
        shockwave_cooldown = 10  # 10 seconds cooldown

    # Update cooldowns
    if jump_cooldown > 0:
        jump_cooldown -= 1 / 240
    if dash_cooldown > 0:
        dash_cooldown -= 1 / 240
    if shockwave_cooldown > 0:
        shockwave_cooldown -= 1 / 240

    # Move obstacles
    for obstacle in obstacles:
        pos, orn = p.getBasePositionAndOrientation(obstacle)
        if pos[1] < -5:
            # Reset obstacle position
            p.resetBasePositionAndOrientation(obstacle, [pos[0], 5, pos[2]], orn)
            p.resetBaseVelocity(obstacle, linearVelocity=[0, -2, 0])

    # Step simulation
    p.stepSimulation()

    # Check for collision with the goal
    distance_to_goal = math.sqrt(
        (player_pos[0] - goal_position[0]) ** 2
        + (player_pos[1] - goal_position[1]) ** 2
        + (player_pos[2] - goal_position[2]) ** 2
    )
    if distance_to_goal < goal_radius + player_radius:
        win = True
        game_over = True
        print("You Win!")
        print(f"Final Score: {score}")

    # Update score
    for obj in obstacles[:]:
        obj_pos, _ = p.getBasePositionAndOrientation(obj)
        if obj_pos[2] < 0:
            # Object has fallen off the platform
            score += 1
            p.removeBody(obj)
            obstacles.remove(obj)

    # Simple delay to control simulation speed
    time.sleep(1 / 240)

# Disconnect from the physics server
p.disconnect()
