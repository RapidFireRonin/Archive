import pygame

# Define some colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)

class Aragorn_UI:
    def __init__(self):
        self.background_image = None
        self.title = None
        self.button_text = ['', '', '']
        self.button_position = [(0, 0), (0, 0), (0, 0)]
        self.button_rects = [None, None, None]
        self.ui_surface = None

    def set_background(self, image_path):
        self.background_image = pygame.image.load(image_path)

    def set_title(self, title_text, font_size=50):
        font = pygame.font.SysFont(None, font_size)
        text = font.render(title_text, True, WHITE)
        self.title = (text, (0, 50))

    def set_button_text(self, text_list, font_size=30):
        for i, button_text in enumerate(text_list):
            font = pygame.font.SysFont(None, font_size)
            text = font.render(button_text, True, BLACK)
            self.button_text[i] = (text, self.button_position[i])

    def set_button_pos(self, pos_list):
        self.button_position = pos_list
        for i, pos in enumerate(pos_list):
            self.button_rects[i] = pygame.Rect(pos[0], pos[1], 200, 50)

    def build(self):
        self.ui_surface = pygame.Surface((1200, 800))
        self.ui_surface.blit(self.background_image, (0, 0))
        if self.title:
            self.ui_surface.blit(*self.title)
        for i, (text, pos) in enumerate(zip(self.button_text, self.button_position)):
            self.ui_surface.blit(*text)
            self.button_rects[i].move_ip(pos)
            pygame.draw.rect(self.ui_surface, BLACK, self.button_rects[i], 2)
        return self.ui_surface
