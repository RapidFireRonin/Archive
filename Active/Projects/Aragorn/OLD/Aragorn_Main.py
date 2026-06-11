import pygame

# Set up the Pygame window
WINDOW_SIZE = (1200, 800)
screen = pygame.display.set_mode(WINDOW_SIZE)
pygame.display.set_caption("The Early Life of a Ranger")

from aragorn_uI import Aragorn_UI
from aragorn_intro import Aragorn_intro

# Define some colors
BLACK = (0, 0, 0)

# Initialize Pygame
pygame.init()


# Create the UI
ui_surface = Aragorn_UI(r'C:\Users\Nazgul\Documents\Aragorn_UI.jpg')

# Set up the game loop
running = True
while running:

    # Handle events
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if ui_surface.get_rect().collidepoint(event.pos):
                Aragorn_intro(screen)

    # Draw the UI
    screen.blit(ui_surface, (0, 0))

    # Update the screen
    pygame.display.update()

# Quit Pygame
pygame.quit()
