# Game Configuration

# Window Settings
WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 800
WINDOW_TITLE = "GRAVITY: INVASION"

# Colors
COLOR_BG = "#0a0a0a"
COLOR_ACCENT = "#00ffaa"  # Alien Green
COLOR_TEXT = "#ffffff"
COLOR_WARNING = "#ff0055" # Danger/Glitch

# Game Mechanics
MAX_SUSPICION = 100
STARTING_SUSPICION = 0

# Alien Tells (Clues to look for in dialogue)
TELLS = [
    "LACK_OF_EMOTION",   # Responses are too logical or cold
    "IDIOM_CONFUSION",   # Takes metaphors literally
    "MEMORY_GAP",        # Can't recall specific past events
    "REPETITION",        # Repeats phrases robotically
    "OBSESSION_WITH_WATER" # Weird thirst or focus on hydration
]

# Character Archetypes
ARCHETYPES = {
    "JOURNALIST": {
        "name": "Elena",
        "role": "Investigative Journalist",
        "ability": "Press Pass (Unlock restricted areas)",
        "image": "assets/char_journalist.png",
        "intro": "Investigate the strange events at the cafe."
    },
    "WORKER": {
        "name": "Jack",
        "role": "Construction Worker",
        "ability": "Heavy Lifting (Force open paths)",
        "image": "assets/char_worker.png",
        "intro": "Discover what lies beneath the city."
    },
    "DOCTOR": {
        "name": "Dr. Aris",
        "role": "ER Surgeon",
        "ability": "Medical Scan (Detect physiological anomalies)",
        "image": "assets/char_doctor.png",
        "intro": "Treat the infected patients in the ER."
    }
}

# Main Config Export
STORY_CONFIG = {
    "characters": ARCHETYPES,
    "finale": {
        "win": "TARGET NEUTRALIZED. HUMANITY SAVED.",
        "lose": "INNOCENT CASUALTY. INVASION SUCCESSFUL."
    }
}
