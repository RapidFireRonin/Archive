import sys
import random
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QPushButton, QLabel, QListWidget,
    QTextEdit, QVBoxLayout, QHBoxLayout, QStackedWidget, QLineEdit, QMessageBox,
    QSlider, QDialog, QGridLayout, QComboBox
)
from PyQt5.QtCore import Qt


class Game(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("The Enigma of Blackwood Manor")
        self.setGeometry(100, 100, 1000, 700)

        self.solved = False
        self.clues_found = []
        self.inventory = []
        self.current_location = 'Main Hall'
        self.locations_visited = set()

        # Correct answers for solving the mystery
        self.correct_suspect = 'Lady Beatrice Blackwood'
        self.correct_method = 'Poison'
        self.correct_motive = 'Inheritance'

        # Game Data
        self.initialize_game_data()
        self.initUI()

    def initialize_game_data(self):
        # Locations with descriptions and connected rooms
        self.locations = {
            'Main Hall': {
                'description': 'An opulent hall with a grand staircase, its walls adorned with portraits of stern ancestors whose gazes seem to follow you.',
                'connected_rooms': ['Library', 'Study', 'Dining Room', 'Garden', 'Gallery']
            },
            'Library': {
                'description': 'Rows upon rows of dusty books line the walls, the scent of old parchment fills the air.',
                'connected_rooms': ['Main Hall', 'Secret Passage'],
                'puzzle_solved': False  # For Safe Combination Puzzle
            },
            'Study': {
                'description': 'An elegant room filled with antique furniture and a large mahogany desk cluttered with papers.',
                'connected_rooms': ['Main Hall'],
                'puzzle_solved': False  # For Cipher Puzzle
            },
            'Dining Room': {
                'description': 'A grand table set for a feast that never happened, silverware tarnished by time.',
                'connected_rooms': ['Main Hall', 'Kitchen']
            },
            'Kitchen': {
                'description': 'The aroma of unfinished cooking lingers, pots and pans are left unattended.',
                'connected_rooms': ['Dining Room', 'Pantry']
            },
            'Garden': {
                'description': 'A misty garden where statues of mythical creatures seem to watch your every move.',
                'connected_rooms': ['Main Hall', 'Boat House', 'Graveyard']
            },
            'Boat House': {
                'description': 'An old boat house by the lake; the water is eerily still, reflecting the moonlight.',
                'connected_rooms': ['Garden']
            },
            'Gallery': {
                'description': 'An art gallery filled with priceless paintings and sculptures, each with their own dark history.',
                'connected_rooms': ['Main Hall', 'Secret Passage'],
                'puzzle_solved': False  # For Painting Puzzle
            },
            'Secret Room': {
                'description': 'A hidden chamber filled with mysterious artifacts and forgotten secrets.',
                'connected_rooms': []
            },
            'Secret Passage': {
                'description': 'A narrow, dimly lit passage connecting the Library and the Gallery.',
                'connected_rooms': ['Library', 'Gallery']
            },
            'Pantry': {
                'description': 'Shelves stocked with various ingredients and supplies, some long expired.',
                'connected_rooms': ['Kitchen']
            },
            'Graveyard': {
                'description': 'Old tombstones covered in moss, whispers seem to emanate from the shadows between them.',
                'connected_rooms': ['Garden'],
                'puzzle_solved': False  # For Riddle Puzzle
            },
            'Music Room': {
                'description': 'An elegant room with a grand piano and various musical instruments, silent yet echoing past melodies.',
                'connected_rooms': ['Study'],
                'puzzle_solved': False  # For Music Puzzle
            }
        }

        # NPCs with detailed backgrounds, secrets, and relationships
        self.npcs = {
            'Lady Beatrice Blackwood': {
                'interrogated': False,
                'alibi': 'I was in my chambers, draped in sorrow, mourning the untimely loss of my husband.',
                'motive': 'With his passing, I inherit the entirety of Blackwood Manor.',
                'secrets': 'Truth be told, I found solace in the arms of the groundskeeper.',
                'dialogue': 'These are dark times indeed, detective.',
                'location': 'Gallery'
            },
            'Sir Reginald Fitzroy': {
                'interrogated': False,
                'alibi': 'Lost in the pages of a book in the library, I was oblivious to the world.',
                'motive': 'He stripped me from his will; years of loyalty meant nothing to him.',
                'secrets': 'Debts have been haunting me, and a shadowy figure demands repayment.',
                'dialogue': 'I assure you, I had nothing to do with this dreadful affair.',
                'location': 'Library'
            },
            'Madame Vivian Sinclair': {
                'interrogated': False,
                'alibi': 'I was pouring my soul into the piano in the music room.',
                'motive': 'He sabotaged my career, leaving me in ruins.',
                'secrets': "I am his illegitimate daughter, a secret he kept buried.",
                'dialogue': 'The melodies soothe my troubled soul, perhaps they can soothe yours.',
                'location': 'Music Room'
            },
            'Chef Lorenzo Rossi': {
                'interrogated': False,
                'alibi': 'The kitchen was my domain last night, preparing a feast that was never consumed.',
                'motive': 'He intended to dismiss me, tarnishing my reputation.',
                'secrets': 'I am no mere chef; I seek documents that could alter nations.',
                'dialogue': 'The secret is always in the sauce, but perhaps secrets are elsewhere too.',
                'location': 'Kitchen'
            },
            'Groundskeeper Oliver Twist': {
                'interrogated': False,
                'alibi': 'The gardens needed tending, even under the moon\'s watch.',
                'motive': 'Years of mistreatment have sown seeds of resentment.',
                'secrets': 'My heart belongs to Lady Beatrice; our bond is unspoken yet profound.',
                'dialogue': 'The roses demand constant care, much like the truths we hide.',
                'location': 'Garden'
            },
            'Butler James Worthington': {
                'interrogated': False,
                'alibi': 'Ensuring the manor ran like clockwork was my sole focus.',
                'motive': 'I am the keeper of their secrets, and knowledge is power.',
                'secrets': 'I have been blackmailing members of this household for years.',
                'dialogue': 'At your service, as always, though these are trying times.',
                'location': 'Main Hall'
            }
        }

        # Clues with detailed descriptions and connections to the mystery
        self.clues = {
            'Bloodstained Letter': {
                'found': False,
                'location': 'Study',
                'description': 'A letter with cryptic symbols, perhaps hiding a deeper confession.',
                'full_text': '',  # Will be filled after solving cipher
                'related_to': ['Madame Vivian Sinclair']
            },
            'Broken Pocket Watch': {
                'found': False,
                'location': 'Library',
                'description': 'A pocket watch stopped precisely at 11 PM, potentially marking the time of death.',
                'related_to': ['Sir Reginald Fitzroy']
            },
            'Poison Vial': {
                'found': False,
                'location': 'Pantry',
                'description': 'An empty vial labeled "Nightshade", a deadly poison known for its subtlety.',
                'related_to': ['Chef Lorenzo Rossi']
            },
            'Torn Photograph': {
                'found': False,
                'location': 'Garden',
                'description': 'A photograph showing Lady Beatrice and Oliver in a secret embrace, torn hastily.',
                'related_to': ['Lady Beatrice Blackwood', 'Groundskeeper Oliver Twist']
            },
            'Muddy Boots': {
                'found': False,
                'location': 'Boat House',
                'description': 'A pair of muddy boots matching footprints leading away from the crime scene.',
                'related_to': ['Butler James Worthington']
            },
            'Hidden Documents': {
                'found': False,
                'location': 'Secret Room',
                'description': "Documents revealing Sir Reginald's staggering debts and blackmail letters signed by James Worthington.",
                'related_to': ['Sir Reginald Fitzroy', 'Butler James Worthington']
            },
            'Diary Entry': {
                'found': False,
                'location': 'Gallery',
                'description': 'An entry in Lady Beatrice’s diary expressing regret over a "necessary act" to secure her future.',
                'related_to': ['Lady Beatrice Blackwood']
            },
            'Musical Sheet': {
                'found': False,
                'location': 'Music Room',
                'description': 'A sheet of music with peculiar markings that could be a coded message.',
                'related_to': ['Madame Vivian Sinclair']
            },
            'Riddle Scroll': {
                'found': False,
                'location': 'Graveyard',
                'description': 'A scroll with a riddle that may lead to a hidden key or secret.',
                'related_to': []
            }
        }

    def initUI(self):
        # Set background image for the entire window
        image_path = r"C:/Users/Garrett/Downloads/Wide_shot_mystery.webp"
        self.setStyleSheet(f"QMainWindow {{background-image: url('{image_path}'); background-repeat: no-repeat; background-position: center;}}")

        # Create the main stacked widget to switch between the start screen and the game screen
        self.stacked_widget = QStackedWidget()
        self.setCentralWidget(self.stacked_widget)

        # Create the start screen widget
        self.start_screen = QWidget()
        self.start_layout = QVBoxLayout()
        self.start_screen.setLayout(self.start_layout)

        self.title_label = QLabel("Welcome to 'The Enigma of Blackwood Manor'!")
        self.title_label.setAlignment(Qt.AlignCenter)
        self.title_label.setStyleSheet("font-size: 24px; font-weight: bold; color: white;")
        self.start_layout.addWidget(self.title_label)

        self.start_button = QPushButton("Begin Game")
        self.start_button.setFixedSize(200, 50)
        self.start_button.clicked.connect(self.start_game)
        self.start_layout.addWidget(self.start_button, alignment=Qt.AlignCenter)

        # Create the game screen widget
        self.game_screen = QWidget()
        self.game_layout = QHBoxLayout()
        self.game_screen.setLayout(self.game_layout)

        # Left panel - Options
        left_panel = QVBoxLayout()

        # Location options
        self.location_list = QListWidget()
        self.location_list.currentItemChanged.connect(self.move_to_location)
        left_panel.addWidget(QLabel("Move to Location:"))
        left_panel.addWidget(self.location_list)

        # NPC options
        self.npc_list = QListWidget()
        self.npc_list.currentItemChanged.connect(self.interrogate_npc)
        left_panel.addWidget(QLabel("Interrogate NPC:"))
        left_panel.addWidget(self.npc_list)

        # Clues found
        self.clue_list = QListWidget()
        self.clue_list.currentItemChanged.connect(self.show_clue_description)  # Connect to show description
        left_panel.addWidget(QLabel("Clues Found:"))
        left_panel.addWidget(self.clue_list)

        # Inventory items
        self.inventory_list = QListWidget()
        left_panel.addWidget(QLabel("Inventory:"))
        left_panel.addWidget(self.inventory_list)

        # Solve button
        self.solve_button = QPushButton("Solve the Mystery")
        self.solve_button.clicked.connect(self.solve_mystery)
        left_panel.addWidget(self.solve_button)

        # Right panel - Display and Interrogation
        right_panel = QVBoxLayout()
        self.display = QTextEdit()
        self.display.setReadOnly(True)
        right_panel.addWidget(QLabel("Game Display:"))
        right_panel.addWidget(self.display)

        # Interrogation options area
        self.interrogation_layout = QVBoxLayout()
        right_panel.addLayout(self.interrogation_layout)

        # Set layouts
        self.game_layout.addLayout(left_panel, 30)
        self.game_layout.addLayout(right_panel, 70)

        # Add both screens to the stacked widget
        self.stacked_widget.addWidget(self.start_screen)
        self.stacked_widget.addWidget(self.game_screen)

    def start_game(self):
        self.stacked_widget.setCurrentWidget(self.game_screen)
        self.initialize_game_data()
        self.location_list.clear()
        self.location_list.addItems(self.locations.keys())
        self.display_introduction()
        self.update_npc_list()
        current_row = self.location_list.findItems(self.current_location, Qt.MatchExactly)
        if current_row:
            self.location_list.setCurrentItem(current_row[0])

    def display_introduction(self):
        introduction_text = (
            "You are Detective Arthur Hastings, renowned for unraveling the most intricate mysteries.\n"
            "Summoned to the ominous Blackwood Manor, you must investigate the enigmatic death of Lord Henry Blackwood.\n"
            "The manor is steeped in secrets; explore its depths, interrogate its inhabitants, and piece together the truth.\n"
        )
        self.display.clear()
        self.display.append(introduction_text)
        self.display_current_location()

    def display_current_location(self):
        location_desc = self.locations[self.current_location]['description']
        self.display.append(f"\nYou are now in the {self.current_location}.")
        self.display.append(location_desc)
        self.locations_visited.add(self.current_location)
        self.check_for_clues()
        self.update_npc_list()
        self.update_location_list()

    def move_to_location(self):
        selected_item = self.location_list.currentItem()
        if selected_item:
            new_location = selected_item.text()
            if new_location == self.current_location:
                return
            if new_location in self.locations[self.current_location]['connected_rooms']:
                self.current_location = new_location
                self.display_current_location()
            else:
                self.display.append(f"\nYou can't go directly to {new_location} from {self.current_location}.")
                current_row = self.location_list.findItems(self.current_location, Qt.MatchExactly)
                if current_row:
                    self.location_list.setCurrentItem(current_row[0])

    def update_location_list(self):
        for index in range(self.location_list.count()):
            item = self.location_list.item(index)
            location = item.text()
            if location in self.locations[self.current_location]['connected_rooms']:
                item.setForeground(Qt.black)
            else:
                item.setForeground(Qt.gray)

    def update_npc_list(self):
        self.npc_list.clear()
        for npc_name, npc_data in self.npcs.items():
            if npc_data['location'] == self.current_location and not self.solved:
                self.npc_list.addItem(npc_name)

    def interrogate_npc(self):
        npc_item = self.npc_list.currentItem()
        if npc_item:
            npc_name = npc_item.text()
            npc_data = self.npcs[npc_name]
            self.display.append(f"\nYou approach {npc_name}.")
            self.display.append(f"{npc_name}: {npc_data['dialogue']}")
            npc_data['interrogated'] = True

            # Clear interrogation buttons
            for i in reversed(range(self.interrogation_layout.count())):
                widget = self.interrogation_layout.itemAt(i).widget()
                if widget:
                    widget.deleteLater()

            # Add interrogation buttons
            self.add_interrogation_button("Ask about alibi", lambda: self.ask_about_alibi(npc_name))
            self.add_interrogation_button("Ask about motive", lambda: self.ask_about_motive(npc_name))
            self.add_interrogation_button("Press for secrets", lambda: self.press_for_secrets(npc_name))
            self.add_interrogation_button("Present evidence", lambda: self.present_evidence(npc_name))
            self.add_interrogation_button("Conclude interrogation", self.clear_interrogation_options)

    def add_interrogation_button(self, text, callback):
        button = QPushButton(text)
        button.clicked.connect(callback)
        button.adjustSize()
        self.interrogation_layout.addWidget(button)

    def clear_interrogation_options(self):
        for i in reversed(range(self.interrogation_layout.count())):
            widget = self.interrogation_layout.itemAt(i).widget()
            if widget:
                widget.deleteLater()
        self.display.append("\nYou conclude the interrogation.")

    def ask_about_alibi(self, npc_name):
        self.display.append(f"\nYou ask {npc_name} about their alibi.")
        self.display.append(f"{npc_name}: {self.npcs[npc_name]['alibi']}")

    def ask_about_motive(self, npc_name):
        self.display.append(f"\nYou inquire about {npc_name}'s relationship with the victim.")
        self.display.append(f"{npc_name}: {self.npcs[npc_name]['motive']}")

    def press_for_secrets(self, npc_name):
        self.display.append(f"\nYou press {npc_name} for any secrets they might be hiding.")
        if npc_name in self.get_suspects_with_evidence():
            self.display.append(f"{npc_name} hesitates and reveals: {self.npcs[npc_name]['secrets']}")
        else:
            self.display.append(f"{npc_name}: I have nothing more to say.")

    def check_for_clues(self):
        clues_in_location = [clue_name for clue_name, clue_data in self.clues.items()
                             if clue_data['location'] == self.current_location and not clue_data['found']]
        if clues_in_location:
            for clue_name in clues_in_location:
                clue_data = self.clues[clue_name]
                if clue_name == 'Bloodstained Letter' and not self.locations['Study'].get('puzzle_solved', False):
                    self.display.append("You notice a letter on the desk with cryptic symbols.")
                    self.display.append("Perhaps solving it will reveal its message.")
                    self.start_cipher_puzzle()
                    return  # Wait until puzzle is solved
                elif clue_name == 'Hidden Documents' and 'Secret Room' in self.locations[self.current_location]['connected_rooms']:
                    self.display.append("You find a stack of hidden documents.")
                    clue_data['found'] = True
                    self.clues_found.append(clue_name)
                    self.clue_list.addItem(clue_name)
                elif clue_name == 'Torn Photograph' and not self.locations['Garden'].get('puzzle_solved', False):
                    self.display.append("You find pieces of a torn photograph scattered around.")
                    self.display.append("Maybe you can piece it back together.")
                    self.start_jigsaw_puzzle()
                    return  # Wait until puzzle is solved
                elif clue_name == 'Musical Sheet' and not self.locations['Music Room'].get('puzzle_solved', False):
                    self.display.append("A musical sheet with peculiar markings catches your eye.")
                    self.display.append("Playing it might reveal something.")
                    self.start_music_puzzle()
                    return  # Wait until puzzle is solved
                elif clue_name == 'Riddle Scroll' and not self.locations['Graveyard'].get('puzzle_solved', False):
                    self.display.append("You find a scroll with a riddle inscribed on it.")
                    self.display.append("Solving it could unveil a secret.")
                    self.start_riddle_puzzle()
                    return  # Wait until puzzle is solved
                else:
                    self.display.append(f"You notice something: {clue_data['description']}")
                    clue_data['found'] = True
                    self.clues_found.append(clue_name)
                    self.clue_list.addItem(clue_name)
        else:
            # Check for special cases
            if self.current_location == 'Secret Passage' and 'Secret Room' not in self.locations[self.current_location]['connected_rooms']:
                self.display.append("You find a locked door in the passage.")
                self.display.append("Perhaps there's a way to unlock it.")
                self.start_lock_picking_game()
            else:
                self.display.append("You find nothing unusual here.")

    def present_evidence(self, npc_name):
        if not self.clues_found:
            self.display.append("You have no evidence to present.")
            return
        self.display.append(f"\nYou present evidence to {npc_name}.")
        # For simplicity, you can iterate through evidence here or expand logic as needed

    def solve_mystery(self):
        if len(self.clues_found) < 5:
            self.display.append("\nYou feel you don't have enough evidence yet.")
            return

        # Create a dialog to select suspect, method, and motive
        self.solve_dialog = SolveMysteryDialog(self)
        self.solve_dialog.show()

    def get_suspects_with_evidence(self):
        suspects = set()
        for clue_name in self.clues_found:
            related_npcs = self.clues[clue_name]['related_to']
            suspects.update(related_npcs)
        return suspects

    def end_game(self, solved):
        if solved:
            self.display.append("\nCongratulations! You have correctly solved the mystery.")
        else:
            self.display.append("\nYour deductions were incorrect. The true culprit remains at large.")
        self.solved = True
        self.solve_button.setDisabled(True)
        self.location_list.setDisabled(True)
        self.npc_list.setDisabled(True)

    # Mini-games implementations
    def start_cipher_puzzle(self):
        self.cipher_window = CipherPuzzle(self)
        self.cipher_window.show()

    def start_lock_picking_game(self):
        self.lock_picking_window = LockPickingGame(self)
        self.lock_picking_window.show()

    def start_jigsaw_puzzle(self):
        self.jigsaw_window = JigsawPuzzle(self)
        self.jigsaw_window.show()

    def start_music_puzzle(self):
        self.music_window = MusicPuzzle(self)
        self.music_window.show()

    def start_riddle_puzzle(self):
        self.riddle_window = RiddlePuzzle(self)
        self.riddle_window.show()

    # New method to show clue description
    def show_clue_description(self):
        clue_item = self.clue_list.currentItem()
        if clue_item:
            clue_name = clue_item.text()
            clue_data = self.clues[clue_name]
            self.display.append(f"\nClue: {clue_name}")
            self.display.append(f"Description: {clue_data['description']}")
            if clue_name == 'Bloodstained Letter' and clue_data['full_text']:
                self.display.append(f"Full Text:\n{clue_data['full_text']}")
            if clue_data['related_to']:
                related_npcs = ', '.join(clue_data['related_to'])
                self.display.append(f"Related to: {related_npcs}")
            else:
                self.display.append("Related to: Unknown")


class CipherPuzzle(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Cipher Puzzle")
        self.setGeometry(200, 200, 400, 300)
        layout = QVBoxLayout()

        # Ciphered message
        self.cipher_text = QLabel("L fdph, L vdz, L frqtxhuhg.")
        layout.addWidget(self.cipher_text)

        # Caesar cipher template
        self.template_label = QLabel("Caesar Cipher Shift 3:\n"
                                     "Plain:  ABCDEFGHIJKLMNOPQRSTUVWXYZ\n"
                                     "Cipher: DEFGHIJKLMNOPQRSTUVWXYZABC")
        layout.addWidget(self.template_label)

        # Input area
        self.answer_input = QLineEdit()
        layout.addWidget(self.answer_input)

        # Submit and Close buttons
        buttons_layout = QHBoxLayout()
        submit_button = QPushButton("Submit")
        submit_button.clicked.connect(self.check_answer)
        buttons_layout.addWidget(submit_button)

        close_button = QPushButton("Close")
        close_button.clicked.connect(self.close)
        buttons_layout.addWidget(close_button)

        layout.addLayout(buttons_layout)

        self.setLayout(layout)

    def check_answer(self):
        answer = self.answer_input.text()
        expected_answer = "I came, I saw, I conquered."
        if answer.strip().lower() == expected_answer.lower():
            QMessageBox.information(self, "Correct!", "You have solved the cipher.")
            # Mark the clue as found
            self.parent().clues['Bloodstained Letter']['found'] = True
            self.parent().clues['Bloodstained Letter']['full_text'] = (
                "My dearest Vivian,\n\nI can no longer keep this secret. You are my daughter, and I have failed you as a father. "
                "Forgive me for the years of neglect.\n\nSincerely,\nLord Henry Blackwood"
            )
            self.parent().clues_found.append('Bloodstained Letter')
            self.parent().clue_list.addItem('Bloodstained Letter')
            self.parent().locations['Study']['puzzle_solved'] = True
            self.close()
        else:
            QMessageBox.warning(self, "Incorrect", "That is not the correct answer. Try again.")


class LockPickingGame(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Lock Picking Game")
        self.setGeometry(200, 200, 400, 300)
        layout = QVBoxLayout()

        self.instructions = QLabel("Use the code from the paintings to pick the lock.")
        layout.addWidget(self.instructions)

        # Clue provided elsewhere
        self.parent().display.append("You remember numbers from the paintings in the Gallery: 2, 4, 6.")

        # Create sliders representing the lock pins
        self.sliders = []
        self.correct_positions = [2, 4, 6]  # Positions deduced from the paintings
        for i in range(3):
            slider = QSlider(Qt.Horizontal)
            slider.setMinimum(0)
            slider.setMaximum(10)
            slider.setValue(0)
            layout.addWidget(QLabel(f"Pin {i+1}:"))
            layout.addWidget(slider)
            self.sliders.append(slider)

        # Submit and Close buttons
        buttons_layout = QHBoxLayout()
        submit_button = QPushButton("Try to unlock")
        submit_button.clicked.connect(self.try_unlock)
        buttons_layout.addWidget(submit_button)

        close_button = QPushButton("Close")
        close_button.clicked.connect(self.close)
        buttons_layout.addWidget(close_button)

        layout.addLayout(buttons_layout)

        self.setLayout(layout)

    def try_unlock(self):
        positions = [slider.value() for slider in self.sliders]
        if positions == self.correct_positions:
            QMessageBox.information(self, "Unlocked", "You have picked the lock successfully!")
            # Allow access to Secret Room
            self.parent().locations['Secret Passage']['connected_rooms'].append('Secret Room')
            self.parent().locations['Secret Room']['connected_rooms'].append('Secret Passage')
            self.parent().display.append("You have unlocked the door to the Secret Room.")
            self.close()
        else:
            QMessageBox.warning(self, "Failed", "The lock didn't open. Check the clues and try again.")


class JigsawPuzzle(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Jigsaw Puzzle")
        self.setGeometry(200, 200, 400, 300)
        layout = QVBoxLayout()

        self.instructions = QLabel("Arrange the pieces to form the photograph.")
        layout.addWidget(self.instructions)

        # For simplicity, represent pieces as buttons
        self.pieces = ['Left Piece', 'Center Piece', 'Right Piece']
        random.shuffle(self.pieces)

        self.buttons = []
        self.positions = []
        for piece in self.pieces:
            button = QPushButton(piece)
            button.clicked.connect(self.swap_pieces)
            layout.addWidget(button)
            self.buttons.append(button)
            self.positions.append(piece)

        # Check and Close buttons
        buttons_layout = QHBoxLayout()
        check_button = QPushButton("Check")
        check_button.clicked.connect(self.check_puzzle)
        buttons_layout.addWidget(check_button)

        close_button = QPushButton("Close")
        close_button.clicked.connect(self.close)
        buttons_layout.addWidget(close_button)

        layout.addLayout(buttons_layout)

        self.setLayout(layout)

    def swap_pieces(self):
        sender = self.sender()
        index = self.buttons.index(sender)
        # Swap with the next piece
        next_index = (index + 1) % len(self.buttons)
        self.positions[index], self.positions[next_index] = self.positions[next_index], self.positions[index]
        # Update buttons
        self.buttons[index].setText(self.positions[index])
        self.buttons[next_index].setText(self.positions[next_index])

    def check_puzzle(self):
        if self.positions == ['Left Piece', 'Center Piece', 'Right Piece']:
            QMessageBox.information(self, "Success", "You have assembled the photograph.")
            # Mark the clue as found
            self.parent().clues['Torn Photograph']['found'] = True
            self.parent().clues_found.append('Torn Photograph')
            self.parent().clue_list.addItem('Torn Photograph')
            self.parent().locations['Garden']['puzzle_solved'] = True
            self.close()
        else:
            QMessageBox.warning(self, "Incorrect", "The pieces are not in the correct order.")


class MusicPuzzle(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Music Puzzle")
        self.setGeometry(200, 200, 400, 300)
        layout = QVBoxLayout()

        self.instructions = QLabel("Play the correct sequence on the piano.")
        layout.addWidget(self.instructions)

        # Clue provided elsewhere
        self.parent().display.append("The musical sheet highlights notes: C, E, G.")

        # Piano keys represented as buttons
        self.keys = ['C', 'D', 'E', 'F', 'G', 'A', 'B']
        self.correct_sequence = ['C', 'E', 'G']
        self.input_sequence = []

        grid_layout = QGridLayout()
        for i, note in enumerate(self.keys):
            button = QPushButton(note)
            button.clicked.connect(self.play_note)
            grid_layout.addWidget(button, i // 4, i % 4)
        layout.addLayout(grid_layout)

        # Submit button
        submit_button = QPushButton("Submit Sequence")
        submit_button.clicked.connect(self.check_sequence)
        layout.addWidget(submit_button)

        self.setLayout(layout)

    def play_note(self):
        sender = self.sender()
        note = sender.text()
        self.input_sequence.append(note)
        self.parent().display.append(f"You played note: {note}")

    def check_sequence(self):
        if self.input_sequence == self.correct_sequence:
            QMessageBox.information(self, "Melody", "A hidden compartment opens revealing a clue.")
            # Mark the clue as found
            self.parent().clues['Musical Sheet']['found'] = True
            self.parent().clues_found.append('Musical Sheet')
            self.parent().clue_list.addItem('Musical Sheet')
            self.parent().locations['Music Room']['puzzle_solved'] = True
            self.close()
        else:
            QMessageBox.warning(self, "Incorrect", "The sequence doesn't seem right. Try again.")
            self.input_sequence.clear()


class RiddlePuzzle(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Riddle Puzzle")
        self.setGeometry(200, 200, 400, 200)
        layout = QVBoxLayout()

        self.riddle = QLabel("I speak without a mouth and hear without ears. I have nobody, but I come alive with wind. What am I?")
        layout.addWidget(self.riddle)

        # Input area
        self.answer_input = QLineEdit()
        layout.addWidget(self.answer_input)

        # Submit button
        submit_button = QPushButton("Submit Answer")
        submit_button.clicked.connect(self.check_answer)
        layout.addWidget(submit_button)

        self.setLayout(layout)

    def check_answer(self):
        answer = self.answer_input.text()
        expected_answer = "Echo"
        if answer.strip().lower() == expected_answer.lower():
            QMessageBox.information(self, "Correct!", "The riddle has been solved.")
            # Perhaps unlock a clue or provide information
            self.parent().display.append("A hidden gravestone shifts, revealing an old key.")
            # Add key to inventory
            self.parent().inventory.append('Old Key')
            self.parent().inventory_list.addItem('Old Key')
            self.parent().locations['Graveyard']['puzzle_solved'] = True
            self.close()
        else:
            QMessageBox.warning(self, "Incorrect", "That is not the correct answer. Try again.")


def main():
    app = QApplication(sys.argv)
    game = Game()
    game.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
