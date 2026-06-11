import pygame
import json
from aragorn_uI import Aragorn_UI
# Debugging libraries
import pdb
# Linting libraries
import pylint


# Set up the Pygame window
WINDOW_SIZE = (1200, 800)
screen = pygame.display.set_mode(WINDOW_SIZE)
pygame.display.set_caption("The Early Life of a Ranger")

# Initialize Pygame
pygame.init()

# Define some colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)

# Load the game data
with open('game_data.json') as f:
    game_data = json.load(f)

# Create the UI using the Aragorn_UI library
ui_builder = Aragorn_UI()
ui_builder.set_background(game_data['ui']['background_image'])
ui_builder.set_title(game_data['ui']['title'])
ui_builder.set_button_text(game_data['ui']['button_text'])
ui_builder.set_button_pos(game_data['ui']['button_position'])
ui_surface = ui_builder.build()
pygame.display.update()

# Set up the game loop
running = True
current_screen = 'intro'

while running:
    # Handle events
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if ui_builder.get_button_rect().collidepoint(event.pos):
                current_screen = 'gameplay'
                
# Load the current screen's data
                with open(f'{current_screen}.json') as f:
                    screen_data = json.load(f)
        
# Draw the UI
                screen.blit(ui_surface, (0, 0))

    pygame.display.flip()

# Load the current screen's data
with open(f'{current_screen}.json') as f:
    screen_data = json.load(f)
        
# Draw the UI
screen.blit(ui_surface, (0, 0))

# Draw the screen's text
font = pygame.font.SysFont(None, screen_data['font_size'])
for i, line in enumerate(screen_data['text']):
    text = font.render(line, True, BLACK)
    text_pos = (screen_data['text_position'][i][0], screen_data['text_position'][i][1] + (i * font.get_height()))
    screen.blit(text, text_pos)


    # Update the screen
    pygame.display.update()

# Quit Pygame
pygame.quit()
