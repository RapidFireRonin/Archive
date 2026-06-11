import pygame
import sys

# Initialize Pygame
pygame.init()

# Set up the display
WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Bouncing Ball Game")

# Colors
WHITE = (255, 255, 255)
BLUE = (0, 0, 255)
GREEN = (0, 255, 0)

# Ball properties
ball_radius = 20
ball_x, ball_y = WIDTH // 2, HEIGHT // 2
ball_speed_x, ball_speed_y = 5, 5

# Breakable object properties
object_width, object_height = 100, 20
object_x, object_y = WIDTH // 2 - object_width // 2, 100
object_active = True

# Game loop
clock = pygame.time.Clock()

while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

    # Move the ball
    keys = pygame.key.get_pressed()
    if keys[pygame.K_LEFT]:
        ball_x -= 5
    if keys[pygame.K_RIGHT]:
        ball_x += 5
    if keys[pygame.K_UP]:
        ball_y -= 5
    if keys[pygame.K_DOWN]:
        ball_y += 5

    # Bounce off walls
    if ball_x <= ball_radius or ball_x >= WIDTH - ball_radius:
        ball_speed_x = -ball_speed_x
    if ball_y <= ball_radius or ball_y >= HEIGHT - ball_radius:
        ball_speed_y = -ball_speed_y

    # Check collision with breakable object
    if object_active:
        if (ball_x + ball_radius > object_x and ball_x - ball_radius < object_x + object_width and
            ball_y + ball_radius > object_y and ball_y - ball_radius < object_y + object_height):
            ball_speed_y = -ball_speed_y
            object_active = False

    # Update ball position
    ball_x += ball_speed_x
    ball_y += ball_speed_y

    # Draw everything
    screen.fill(WHITE)
    pygame.draw.circle(screen, BLUE, (int(ball_x), int(ball_y)), ball_radius)
    if object_active:
        pygame.draw.rect(screen, GREEN, (object_x, object_y, object_width, object_height))
    pygame.display.flip()

    # Cap the frame rate
    clock.tick(60)