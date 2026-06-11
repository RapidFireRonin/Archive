import pygame
# Define some colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)

def Aragorn_intro(screen, intro_text):

    # Create a font object for the text
    font = pygame.font.Font('freesansbold.ttf', 16)

    # Define the intro text
    intro_text = [
        "As I sit here in my humble abode in the forests of Middle-earth, my mind wanders back to the world events that have shaped my life.",
        "For years, the forces of darkness have been rising, and I fear that the world is on the brink of war.",
        "The armies of Mordor grow stronger every day, and their agents are scattered throughout the land, seeking to sow chaos and discord.",
        "I have seen their work firsthand - bandits and thieves are more common than ever, and travelers are no longer safe on the roads.",
        "But there is hope, for there are still those who resist the darkness.",
        "The Rangers of the North, of whom I am one, stand watch over the borders of our lands, guarding against the forces of the Shadow.",
        "We are few in number, but our resolve is unbreakable.",
        "And then there are the Elves, who have long fought against the forces of darkness.",
        "They are a proud and noble race, and their skill in battle is unmatched.",
        "If we are to have any chance of defeating the armies of Mordor, we must work together with the Elves.",
        "",
        "But even as we stand against the darkness, there are those who seek to undermine us.",
        "The Council of Gondor, once a bastion of strength and wisdom, has fallen into corruption and disarray.",
        "The Steward of Gondor, Denethor, cares only for his own power and has turned a blind eye to the growing threat.",
        "",
        "And then there are the Dunlendings, a fierce and proud people who have long held a grudge against the people of Rohan.",
        "Their raids and attacks have become more frequent, and there are whispers of alliances between the Dunlendings and the forces of darkness.",
        "",
        "It is a dangerous time to be alive, but I know that I am not alone.",
        "The people of Middle-earth are strong and resilient, and together we will stand against the darkness.",
        "I am Aragorn, son of Arathorn, and I will do everything in my power to protect the land that I love."
    ]

    # Calculate the number of lines that will fit on each page
    max_lines = 12
    num_pages = (len(intro_text) - 1) // max_lines + 1
    page1_text = intro_text[:max_lines]
    page2_text = intro_text[max_lines:]

    # Set up the game loop
    running = True
    page_num = 1
    while running:

        # Handle events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if button_rect.collidepoint(event.pos):
                    page_num = 2

        # Fill the screen with black
        screen.fill(BLACK)

        # Draw the intro text
        if page_num == 1:
            for i, line in enumerate(page1_text):
                text = font.render(line, True, WHITE)
                text_rect = text.get_rect(center=(screen.get_width() // 2, i * 25 + 100))
                screen.blit(text, text_rect)
            if num_pages > 1:
                # Create a button to display the second page
                button_font = pygame.font.Font('freesansbold.ttf', 16)
                button_text = button_font.render('Next', True, WHITE)
                button_rect = button_text.get_rect(center=(screen.get_width() // 2, 550))
                screen.blit(button_text, button_rect)

        elif page_num == 2:
            for i, line in enumerate(page2_text):
                text = font.render(line, True, WHITE)
                text_rect = text.get_rect(center=(screen.get_width() // 2, i * 25 + 100))
                screen.blit(text, text_rect)

        # Update the screen
        pygame.display.update()

    # Return control to the calling function
    return
