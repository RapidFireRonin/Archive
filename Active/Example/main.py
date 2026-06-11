
import sys
import os
import json
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QPushButton, QLabel, QListWidget, QStackedWidget, QHBoxLayout
)
from PyQt6.QtCore import Qt

DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')
STORIES_PATH = os.path.join(DATA_DIR, 'stories.json')
CHARACTERS_PATH = os.path.join(DATA_DIR, 'characters.json')

# Utility functions to load/save data
def load_json(path):
    if not os.path.exists(path):
        return []
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)

def save_json(path, data):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)

# --- Main Pages ---
class MainMenu(QWidget):
    def __init__(self, switch_page):
        super().__init__()
        layout = QVBoxLayout()
        self.label = QLabel('Choose Your Own Adventure')
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.label)
        self.start_btn = QPushButton('Start Game')
        self.settings_btn = QPushButton('Settings')
        layout.addWidget(self.start_btn)
        layout.addWidget(self.settings_btn)
        layout.addStretch()
        self.setLayout(layout)
        self.start_btn.clicked.connect(lambda: switch_page('start_game'))
        self.settings_btn.clicked.connect(lambda: switch_page('settings'))

class StartGame(QWidget):
    def __init__(self, switch_page, start_story):
        super().__init__()
        self.switch_page = switch_page
        self.start_story = start_story
        layout = QVBoxLayout()
        self.label = QLabel('Select a Protagonist Story:')
        layout.addWidget(self.label)
        self.list_widget = QListWidget()
        layout.addWidget(self.list_widget)
        self.back_btn = QPushButton('Back')
        layout.addWidget(self.back_btn)
        self.setLayout(layout)
        self.back_btn.clicked.connect(lambda: switch_page('main_menu'))
        self.list_widget.itemDoubleClicked.connect(self.launch_story)

    def refresh(self, stories):
        self.list_widget.clear()
        for story in stories:
            self.list_widget.addItem(story.get('protagonist', 'Unknown'))

    def launch_story(self, item):
        idx = self.list_widget.row(item)
        self.start_story(idx)

class CharacterManager(QWidget):
    def __init__(self, switch_page):
        super().__init__()
        self.switch_page = switch_page
        layout = QVBoxLayout()
        self.label = QLabel('Manage Characters')
        layout.addWidget(self.label)
        self.list_widget = QListWidget()
        layout.addWidget(self.list_widget)
        btn_row = QHBoxLayout()
        self.edit_btn = QPushButton('Edit')
        self.delete_btn = QPushButton('Delete')
        self.refresh_btn = QPushButton('Refresh')
        btn_row.addWidget(self.edit_btn)
        btn_row.addWidget(self.delete_btn)
        btn_row.addWidget(self.refresh_btn)
        layout.addLayout(btn_row)
        self.back_btn = QPushButton('Back')
        layout.addWidget(self.back_btn)
        self.setLayout(layout)
        self.edit_btn.clicked.connect(self.edit_character)
        self.delete_btn.clicked.connect(self.delete_character)
        self.refresh_btn.clicked.connect(self.refresh)
        self.back_btn.clicked.connect(lambda: self.switch_page('settings'))
        self.refresh()

    def refresh(self):
        self.list_widget.clear()
        self.characters = load_json(CHARACTERS_PATH)
        for c in self.characters:
            self.list_widget.addItem(f"{c['name']} ({c.get('relationship','')})")

    def get_selected_index(self):
        return self.list_widget.currentRow()

    def edit_character(self):
        idx = self.get_selected_index()
        if idx < 0:
            QMessageBox.warning(self, 'No Selection', 'Select a character to edit.')
            return
        char = self.characters[idx]
        dlg = CharacterEditDialog(char)
        if dlg.exec():
            updated = dlg.get_character()
            self.characters[idx] = updated
            save_json(CHARACTERS_PATH, self.characters)
            self.refresh()

    def delete_character(self):
        idx = self.get_selected_index()
        if idx < 0:
            QMessageBox.warning(self, 'No Selection', 'Select a character to delete.')
            return
        char = self.characters[idx]
        reply = QMessageBox.question(self, 'Delete Character', f"Are you sure you want to delete '{char['name']}'?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            del self.characters[idx]
            save_json(CHARACTERS_PATH, self.characters)
            self.refresh()

from PyQt6.QtWidgets import QDialog, QDialogButtonBox
class CharacterEditDialog(QDialog):
    def __init__(self, character):
        super().__init__()
        self.setWindowTitle('Edit Character')
        layout = QVBoxLayout()
        self.name = QLineEdit(character.get('name',''))
        self.rel = QLineEdit(character.get('relationship',''))
        self.desc = QTextEdit(character.get('description',''))
        self.infected = QCheckBox('Infected?')
        self.infected.setChecked(character.get('infected', False))
        self.tells = QLineEdit(', '.join(character.get('tells', [])))
        layout.addWidget(QLabel('Name'))
        layout.addWidget(self.name)
        layout.addWidget(QLabel('Relationship'))
        layout.addWidget(self.rel)
        layout.addWidget(QLabel('Description'))
        layout.addWidget(self.desc)
        layout.addWidget(self.infected)
        layout.addWidget(QLabel('Tells (comma-separated)'))
        layout.addWidget(self.tells)
        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        layout.addWidget(self.buttons)
        self.setLayout(layout)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)

    def get_character(self):
        return {
            'name': self.name.text().strip(),
            'relationship': self.rel.text().strip(),
            'description': self.desc.toPlainText().strip(),
            'infected': self.infected.isChecked(),
            'tells': [t.strip() for t in self.tells.text().split(',') if t.strip()]
        }

class Settings(QWidget):
    def __init__(self, switch_page, add_protagonist, manage_characters, edit_story):
        super().__init__()
        layout = QVBoxLayout()
        self.label = QLabel('Settings')
        layout.addWidget(self.label)
        self.add_protagonist_btn = QPushButton('Add Protagonist')
        layout.addWidget(self.add_protagonist_btn)
        self.edit_story_btn = QPushButton('Edit Story')
        layout.addWidget(self.edit_story_btn)
        self.manage_characters_btn = QPushButton('Manage Characters')
        layout.addWidget(self.manage_characters_btn)
        self.back_btn = QPushButton('Back')
        layout.addWidget(self.back_btn)
        self.setLayout(layout)
        self.add_protagonist_btn.clicked.connect(lambda: add_protagonist())
        self.edit_story_btn.clicked.connect(lambda: edit_story())
        self.manage_characters_btn.clicked.connect(lambda: manage_characters())
        self.back_btn.clicked.connect(lambda: switch_page('main_menu'))

from PyQt6.QtWidgets import QLineEdit, QTextEdit, QListWidgetItem, QComboBox, QCheckBox, QMessageBox

class AddProtagonistWizard(QWidget):
    def __init__(self, switch_page, save_callback):
        super().__init__()
        self.switch_page = switch_page
        self.save_callback = save_callback
        # Always initialize these!
        self.characters = []
        self.scenes_per_day = []
        self.steps = QStackedWidget()
        main_layout = QVBoxLayout()
        main_layout.addWidget(self.steps)
        self.setLayout(main_layout)

        # Step 1: Protagonist Info
        self.protagonist_name = QLineEdit()
        self.protagonist_desc = QTextEdit()
        step1 = QWidget()
        l1 = QVBoxLayout()
        l1.addWidget(QLabel('Step 1: Protagonist Name'))
        l1.addWidget(self.protagonist_name)
        l1.addWidget(QLabel('Description'))
        l1.addWidget(self.protagonist_desc)
        self.next1 = QPushButton('Next')
        l1.addWidget(self.next1)
        step1.setLayout(l1)
        self.steps.addWidget(step1)
        # Always connect next1
        try:
            self.next1.clicked.disconnect()
        except Exception:
            pass
        self.next1.clicked.connect(self.goto_step2)
        print('[DEBUG] Constructor: next1 connected to goto_step2')
        from PyQt6.QtWidgets import QMessageBox
        QMessageBox.information(self, 'DEBUG', 'Constructor: next1 connected to goto_step2')
        print(f'[DEBUG] Constructor: next1 visible: {self.next1.isVisible()}, enabled: {self.next1.isEnabled()}')
        QMessageBox.information(self, 'DEBUG', f'Constructor: next1 visible: {self.next1.isVisible()}, enabled: {self.next1.isEnabled()}')

        # Step 2: Supporting Characters
        self.character_list = QListWidget()
        self.char_name = QLineEdit()
        self.char_rel = QLineEdit()
        self.char_desc = QTextEdit()
        self.char_infected = QCheckBox('Infected?')
        self.char_tells = QLineEdit()
        self.add_char_btn = QPushButton('Add Character')
        self.remove_char_btn = QPushButton('Remove Selected')
        self.next2 = QPushButton('Next')
        self.back2 = QPushButton('Back')
        step2 = QWidget()
        l2 = QVBoxLayout()
        l2.addWidget(QLabel('Step 2: Supporting Characters'))
        l2.addWidget(self.character_list)
        l2.addWidget(QLabel('Name'))
        l2.addWidget(self.char_name)
        l2.addWidget(QLabel('Relationship'))
        l2.addWidget(self.char_rel)
        l2.addWidget(QLabel('Description'))
        l2.addWidget(self.char_desc)
        l2.addWidget(self.char_infected)
        l2.addWidget(QLabel('Tells (comma separated)'))
        l2.addWidget(self.char_tells)
        l2.addWidget(self.add_char_btn)
        l2.addWidget(self.remove_char_btn)
        nav2 = QHBoxLayout()
        nav2.addWidget(self.back2)
        nav2.addWidget(self.next2)
        l2.addLayout(nav2)
        step2.setLayout(l2)
        self.steps.addWidget(step2)
        self.next2.clicked.connect(self.goto_step3)
        self.back2.clicked.connect(self.goto_step1)

        # Step 3: Days/Scenes
        self.day_count = QComboBox()
        self.day_count.addItems([str(i) for i in range(2, 15)])
        self.next1 = QPushButton('Next')
        step3 = QWidget()
        l3 = QVBoxLayout()
        l3.addWidget(QLabel('Step 3: Number of Days'))
        l3.addWidget(self.day_count)
        l3.addWidget(self.next1)
        step3.setLayout(l3)
        self.steps.addWidget(step3)

        # Step 4: Scenes per Day
        self.scene_day_label = QLabel()
        self.scene_list = QListWidget()
        self.scene_name = QLineEdit()
        self.scene_desc = QTextEdit()
        self.scene_characters = QListWidget()
        self.scene_characters.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        self.scene_choices = QLineEdit()
        self.add_scene_btn = QPushButton('Add Scene')
        self.remove_scene_btn = QPushButton('Remove Selected Scene')
        self.next_scene_day_btn = QPushButton('Next Day')
        self.back_scene_day_btn = QPushButton('Previous Day')
        self.finish_btn = QPushButton('Finish')
        self.cancel_btn = QPushButton('Cancel')
        step4 = QWidget()
        l4 = QVBoxLayout()
        l4.addWidget(QLabel('Step 4: Scenes for Each Day'))
        l4.addWidget(self.scene_day_label)
        l4.addWidget(self.scene_list)
        l4.addWidget(self.remove_scene_btn)
        l4.addWidget(QLabel('Scene Name'))
        l4.addWidget(self.scene_name)
        l4.addWidget(QLabel('Description'))
        l4.addWidget(self.scene_desc)
        l4.addWidget(QLabel('Characters in Scene (multi-select below)'))
        l4.addWidget(self.scene_characters)
        l4.addWidget(QLabel('Choices (comma separated)'))
        l4.addWidget(self.scene_choices)
        l4.addWidget(self.add_scene_btn)
        nav4 = QHBoxLayout()
        nav4.addWidget(self.back_scene_day_btn)
        nav4.addWidget(self.next_scene_day_btn)
        nav4.addWidget(self.cancel_btn)
        nav4.addWidget(self.finish_btn)
        l4.addLayout(nav4)
        step4.setLayout(l4)
        self.steps.addWidget(step4)
        self.finish_btn.show()

        # Connect steps
        self.next1.clicked.connect(self.goto_step2)
        self.add_char_btn.clicked.connect(self.add_character)
        self.remove_char_btn.clicked.connect(self.remove_character)
        self.next2.clicked.connect(self.goto_step3)
        self.back2.clicked.connect(self.goto_step1)
        self.add_scene_btn.clicked.connect(self.add_scene)
        self.remove_scene_btn.clicked.connect(self.remove_scene)
        self.next_scene_day_btn.clicked.connect(self.next_scene_day)
        self.back_scene_day_btn.clicked.connect(self.prev_scene_day)
        self.finish_btn.clicked.connect(self.finish_and_save)
        self.cancel_btn.clicked.connect(self.cancel_and_exit)

    def goto_step1(self):
        self.steps.setCurrentIndex(0)

        # State
        self.characters = []
        self.scenes_per_day = []
        self.day_count_val = 7
        self.scene_day_idx = 0
        self.edit_mode = False
        self.edit_story_index = None

    def set_edit_mode(self, story_index=None, story_data=None):
        self.edit_mode = story_index is not None and story_data is not None
        self.edit_story_index = story_index
        from PyQt6.QtWidgets import QMessageBox
        if self.edit_mode:
            # Prefill all fields from story_data and make everything editable
            self.protagonist_name.setText(story_data.get('protagonist', ''))
            self.protagonist_desc.setPlainText(story_data.get('description', ''))
            self.characters = story_data.get('characters', []) if 'characters' in story_data else []
            # If no explicit 'characters', try to extract from scenes
            if not self.characters and 'events' in story_data:
                chars = set()
                for day in story_data['events']:
                    for scene in day.get('scenes', []):
                        for cname in scene.get('characters', []):
                            chars.add(cname)
                self.characters = [{'name': n} for n in chars]
            self.character_list.clear()
            for char in self.characters:
                rel = char.get('relationship', '')
                name = char.get('name', '')
                infected = char.get('infected', False)
                item = QListWidgetItem(f"{name} ({rel}){' [INFECTED]' if infected else ''}")
                self.character_list.addItem(item)
            # Days
            self.day_count_val = story_data.get('days', 7)
            self.day_count.setCurrentText(str(self.day_count_val))
            # Scenes
            self.scenes_per_day = []
            for day in story_data.get('events', []):
                scenes = []
                for scene in day.get('scenes', []):
                    # Ensure characters for each scene are present and editable
                    sc = {
                        'name': scene.get('name', ''),
                        'description': scene.get('description', ''),
                        'characters': list(scene.get('characters', [])),
                        'choices': list(scene.get('choices', []))
                    }
                    scenes.append(sc)
                self.scenes_per_day.append(scenes)
            self.scene_day_idx = 0
            # Always start at step 0 (protagonist info)
            self.steps.setCurrentIndex(0)
            print(f'[DEBUG] set_edit_mode: Starting wizard at step {self.steps.currentIndex()}')
            # Ensure navigation buttons are enabled and connected
            try:
                self.next1.clicked.disconnect()
            except Exception:
                pass
            self.next1.clicked.connect(self.goto_step2)
            self.next1.setEnabled(True)
            # Also enable all navigation and editing controls for all steps
            self.next2.setEnabled(True)
            self.back2.setEnabled(True)
            self.add_char_btn.setEnabled(True)
            self.remove_char_btn.setEnabled(True)
            self.day_count.setEnabled(True)
            self.scene_list.setEnabled(True)
            self.scene_name.setEnabled(True)
            self.scene_desc.setEnabled(True)
            self.scene_characters.setEnabled(True)
            self.scene_choices.setEnabled(True)
            self.add_scene_btn.setEnabled(True)
            self.remove_scene_btn.setEnabled(True)
            self.next_scene_day_btn.setEnabled(True)
            self.back_scene_day_btn.setEnabled(True)
            self.finish_btn.setEnabled(True)
            self.cancel_btn.setEnabled(True)
            print('[DEBUG] set_edit_mode: All wizard steps and controls enabled for editing')
            self.update_scene_day()
            print(f'[DEBUG] set_edit_mode: After update_scene_day, current step: {self.steps.currentIndex()}, finish_btn visible: {self.finish_btn.isVisible()}, enabled: {self.finish_btn.isEnabled()}')
            QMessageBox.information(self, 'DEBUG', 'Edit mode: All fields and navigation are now editable. Save with Finish, discard with Cancel.')
        else:
            # Reset all fields for new story
            self.protagonist_name.clear()
            self.protagonist_desc.clear()
            self.characters = []
            self.character_list.clear()
            self.day_count_val = 7
            self.day_count.setCurrentText('7')
            self.scenes_per_day = []
            self.scene_day_idx = 0
            self.steps.setCurrentIndex(0)
            try:
                self.next1.clicked.disconnect()
            except Exception:
                pass
            self.next1.clicked.connect(self.goto_step2)
            self.next1.setEnabled(True)
            print('[DEBUG] set_edit_mode: next1 connected to goto_step2 (new mode)')
            QMessageBox.information(self, 'DEBUG', f'set_edit_mode: next1 connected to goto_step2 (new mode). Button visible: {self.next1.isVisible()}, enabled: {self.next1.isEnabled()}')


    def goto_step2(self):
        name_val = self.protagonist_name.text()
        print(f'[DEBUG] goto_step2 called. protagonist_name.text() = "{name_val}"')
        QMessageBox.information(self, 'DEBUG', f'goto_step2 called. protagonist_name.text() = "{name_val}"')
        if not name_val.strip():
            print('[DEBUG] Validation failed: protagonist name is empty')
            QMessageBox.warning(self, 'Missing Name', 'Please enter a protagonist name.')
            return
        print('[DEBUG] Validation passed. Advancing to step 2.')
        self.steps.setCurrentIndex(1)
        # Confirm step index
        idx = self.steps.currentIndex()
        print(f'[DEBUG] Current step index after setCurrentIndex(1): {idx}')
        QMessageBox.information(self, 'DEBUG', f'Current step index after setCurrentIndex(1): {idx}')
        if idx != 1:
            print('[DEBUG] Forcing step index to 1 again!')
            self.steps.setCurrentIndex(1)
            QMessageBox.warning(self, 'DEBUG', 'Step did not advance, forcing again!')


    def add_character(self):
        name = self.char_name.text().strip()
        rel = self.char_rel.text().strip()
        desc = self.char_desc.toPlainText().strip()
        infected = self.char_infected.isChecked()
        tells = [t.strip() for t in self.char_tells.text().split(',') if t.strip()]
        if not name:
            QMessageBox.warning(self, 'Missing Name', 'Character must have a name.')
            return
        char = {'name': name, 'relationship': rel, 'description': desc, 'infected': infected, 'tells': tells}
        self.characters.append(char)
        item = QListWidgetItem(f"{name} ({rel}){' [INFECTED]' if infected else ''}")
        self.character_list.addItem(item)
        self.char_name.clear()
        self.char_rel.clear()
        self.char_desc.clear()
        self.char_infected.setChecked(False)
        self.char_tells.clear()

    def remove_character(self):
        idx = self.character_list.currentRow()
        if idx >= 0:
            self.character_list.takeItem(idx)
            self.characters.pop(idx)

    def goto_step3(self):
        if not self.characters:
            QMessageBox.warning(self, 'No Characters', 'Please add at least one supporting character.')
            return
        self.steps.setCurrentIndex(2)

    def goto_step4(self):
        try:
            self.day_count_val = int(self.day_count.currentText())
        except ValueError:
            QMessageBox.warning(self, 'Invalid Number', 'Please enter a valid number of days.')
            return
        self.scenes_per_day = [[] for _ in range(self.day_count_val)]
        self.scene_day_idx = 0
        self.update_scene_day()
        self.steps.setCurrentIndex(3)

    def update_scene_day(self):
        self.scene_day_label.setText(f'Day {self.scene_day_idx + 1} of {self.day_count_val}')
        self.scene_list.clear()
        for scene in self.scenes_per_day[self.scene_day_idx]:
            self.scene_list.addItem(scene['name'])
        self.scene_characters.clear()
        for c in self.characters:
            self.scene_characters.addItem(c['name'])
        self.scene_characters.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        # Navigation button logic
        self.back_scene_day_btn.setEnabled(self.scene_day_idx > 0)
        self.next_scene_day_btn.setEnabled(self.scene_day_idx < self.day_count_val - 1)
        # Only show Finish if on last day
        if self.scene_day_idx == self.day_count_val - 1:
            self.finish_btn.show()
        else:
            self.finish_btn.hide()
        print(f'[DEBUG] update_scene_day: scene_day_idx={self.scene_day_idx}, finish_btn visible={self.finish_btn.isVisible()}, enabled={self.finish_btn.isEnabled()}')
        self.scene_name.clear()
        self.scene_desc.clear()
        self.scene_choices.clear()

    def add_scene(self):
        name = self.scene_name.text().strip()
        desc = self.scene_desc.toPlainText().strip()
        chars = [item.text() for item in self.scene_characters.selectedItems()]
        choices = [c.strip() for c in self.scene_choices.text().split(',') if c.strip()]
        if not name:
            QMessageBox.warning(self, 'Missing Name', 'Scene must have a name.')
            return
        if not chars:
            QMessageBox.warning(self, 'No Characters', 'Please select at least one character for this scene.')
            return
        scene = {'name': name, 'description': desc, 'characters': chars, 'choices': choices}
        self.scenes_per_day[self.scene_day_idx].append(scene)
        self.scene_list.addItem(name)
        self.scene_name.clear()
        self.scene_desc.clear()
        self.scene_choices.clear()

    def remove_scene(self):
        idx = self.scene_list.currentRow()
        if idx >= 0:
            self.scene_list.takeItem(idx)
            self.scenes_per_day[self.scene_day_idx].pop(idx)

    def next_scene_day(self):
        if self.scene_day_idx < self.day_count_val - 1:
            self.scene_day_idx += 1
            self.update_scene_day()

    def prev_scene_day(self):
        if self.scene_day_idx > 0:
            self.scene_day_idx -= 1
            self.update_scene_day()

    def finish_and_save(self):
        # Validate that all scenes have at least one character
        for day_idx, scenes in enumerate(self.scenes_per_day):
            for scene_idx, scene in enumerate(scenes):
                if not scene['characters']:
                    QMessageBox.warning(self, 'Scene Missing Characters', f"Day {day_idx+1}, Scene '{scene['name']}' has no characters assigned. Please select at least one character.")
                    return
        # Save protagonist and story
        protagonist = self.protagonist_name.text().strip()
        desc = self.protagonist_desc.toPlainText().strip()
        # Save supporting characters
        all_chars = load_json(CHARACTERS_PATH)
        for char in self.characters:
            if char not in all_chars:
                all_chars.append(char)
        save_json(CHARACTERS_PATH, all_chars)
        # Save story
        all_stories = load_json(STORIES_PATH)
        story = {
            'protagonist': protagonist,
            'description': desc,
            'days': self.day_count_val,
            'events': [
                {'day': i+1, 'scenes': self.scenes_per_day[i]} for i in range(self.day_count_val)
            ],
            'success_ending': '',
            'failure_endings': []
        }
        if self.edit_mode and self.edit_story_index is not None and 0 <= self.edit_story_index < len(all_stories):
            # Update existing story
            all_stories[self.edit_story_index] = story
            QMessageBox.information(self, 'Saved', 'Story updated!')
        else:
            all_stories.append(story)
            QMessageBox.information(self, 'Saved', 'Protagonist and story saved!')
        save_json(STORIES_PATH, all_stories)
        # Always return to main menu/settings after saving
        self.save_callback()

    def cancel_and_exit(self):
        # Return to menu/settings without saving
        self.save_callback()


from PyQt6.QtWidgets import QTextEdit, QListWidget, QInputDialog
import threading
from api.gpt4o import chat_with_character

class GamePage(QWidget):
    def __init__(self, switch_page):
        super().__init__()
        self.switch_page = switch_page
        self.layout = QVBoxLayout()
        self.setLayout(self.layout)

        self.day_label = QLabel()
        self.scene_label = QLabel()
        self.layout.addWidget(self.day_label)
        self.layout.addWidget(self.scene_label)

        self.chat_area = QTextEdit()
        self.chat_area.setReadOnly(True)
        self.layout.addWidget(self.chat_area)

        self.character_list = QListWidget()
        self.layout.addWidget(QLabel('Characters in Scene:'))
        self.layout.addWidget(self.character_list)

        self.player_input = QLineEdit()
        self.send_btn = QPushButton('Send')
        chat_row = QHBoxLayout()
        chat_row.addWidget(self.player_input)
        chat_row.addWidget(self.send_btn)
        self.layout.addLayout(chat_row)

        self.choices_label = QLabel('Choices:')
        self.layout.addWidget(self.choices_label)
        self.choices_list = QListWidget()
        self.layout.addWidget(self.choices_list)

        self.next_btn = QPushButton('Next')
        self.layout.addWidget(self.next_btn)
        self.restart_btn = QPushButton('Restart Game')
        self.layout.addWidget(self.restart_btn)
        self.restart_btn.hide()

        self.send_btn.clicked.connect(self.handle_chat)
        self.choices_list.itemDoubleClicked.connect(self.handle_choice)
        self.next_btn.clicked.connect(self.handle_next)
        self.restart_btn.clicked.connect(self.restart_game)

        self.reset_game()

    def reset_game(self):
        self.story = None
        self.characters = []
        self.day_idx = 0
        self.scene_idx = 0
        self.current_scene = None
        self.game_over = False
        self.player_choices = []
        self.infected_guess = set()
        self.layout.setEnabled(True)
        self.chat_area.clear()
        self.choices_list.clear()
        self.character_list.clear()
        self.player_input.clear()
        self.next_btn.hide()
        self.restart_btn.hide()
        self.day_label.setText('')
        self.scene_label.setText('')
        self.choices_label.setText('Choices:')

    def start_game(self, story, all_characters):
        self.reset_game()
        self.story = story
        # Get all character names referenced in scenes
        scene_character_names = {ch for d in story['events'] for s in d['scenes'] for ch in s['characters']}
        print('DEBUG: Scene expects characters:', scene_character_names)
        self.characters = [c for c in all_characters if c['name'] in scene_character_names]
        self.day_idx = 0
        self.scene_idx = 0
        self.next_btn.hide()
        self.restart_btn.hide()
        self.show_scene()

    def show_scene(self):
        if self.day_idx >= len(self.story['events']):
            self.trigger_ending()
            return
        day = self.story['events'][self.day_idx]
        if self.scene_idx >= len(day['scenes']):
            # End of day: next day
            self.day_idx += 1
            self.scene_idx = 0
            self.show_scene()
            return
        scene = day['scenes'][self.scene_idx]
        self.current_scene = scene
        self.day_label.setText(f"Day {self.day_idx+1} of {self.story['days']}")
        self.scene_label.setText(f"Scene: {scene['name']}")
        self.chat_area.append(f"--- {scene['description']} ---")
        self.character_list.clear()
        if scene['characters']:
            for cname in scene['characters']:
                self.character_list.addItem(cname)
            self.player_input.setEnabled(True)
            self.send_btn.setEnabled(True)
        else:
            self.character_list.addItem('(No characters present)')
            self.player_input.setEnabled(False)
            self.send_btn.setEnabled(False)
        self.choices_list.clear()
        for choice in scene.get('choices', []):
            self.choices_list.addItem(choice)
        self.next_btn.setVisible(len(scene.get('choices', [])) == 0)
        self.choices_label.setVisible(len(scene.get('choices', [])) > 0)
        self.choices_list.setVisible(len(scene.get('choices', [])) > 0)

    def handle_chat(self):
        selected = self.character_list.currentItem()
        if not selected:
            QMessageBox.warning(self, 'No Character', 'Select a character to chat with.')
            return
        message = self.player_input.text().strip()
        if not message:
            return
        char_name = selected.text()
        char = next((c for c in self.characters if c['name'] == char_name), None)
        if not char:
            self.chat_area.append(f"[Error: Character '{char_name}' not found]")
            return
        self.chat_area.append(f"You to {char_name}: {message}")
        self.player_input.clear()
        # Call GPT-4o in a thread
        def gpt_reply():
            reply = chat_with_character(char, self.current_scene, message, tells=char.get('tells'))
            self.chat_area.append(f"{char_name}: {reply}")
        threading.Thread(target=gpt_reply, daemon=True).start()

    def handle_choice(self, item):
        choice = item.text()
        self.player_choices.append({
            'day': self.day_idx+1,
            'scene': self.current_scene['name'],
            'choice': choice
        })
        # Example: If a choice is to "Guess who is infected" prompt user
        if 'guess' in choice.lower():
            names = [c['name'] for c in self.characters]
            guess, ok = QInputDialog.getItem(self, 'Guess Infected', 'Who do you think is infected?', names, editable=False)
            if ok:
                self.infected_guess.add(guess)
                self.chat_area.append(f"You guessed {guess} is infected.")
        self.next_btn.show()

    def handle_next(self):
        self.scene_idx += 1
        self.show_scene()

    def trigger_ending(self):
        # Determine win or fail
        infected_names = {c['name'] for c in self.characters if c.get('infected')}
        if self.infected_guess and self.infected_guess == infected_names:
            ending = self.story.get('success_ending', 'You win! You identified the infected.')
        else:
            failure_endings = self.story.get('failure_endings', [])
            if not failure_endings:
                ending = 'You failed to identify the infected.'
            else:
                ending = failure_endings[0]
        self.chat_area.append(f"\n=== GAME OVER ===\n{ending}")
        self.player_input.setEnabled(False)
        self.send_btn.setEnabled(False)
        self.choices_list.setEnabled(False)
        self.next_btn.hide()
        self.restart_btn.show()
        self.game_over = True

    def restart_game(self):
        self.switch_page('main_menu')


# --- Main Window ---
class MainWindow(QMainWindow):
    def manage_characters(self):
        self.stacked.setCurrentWidget(self.character_manager)

    def edit_story(self):
        # Open dialog to select story to edit
        self.edit_story_dialog = EditStoryDialog(self.stories, self.select_story_to_edit)
        self.edit_story_dialog.show()

    def select_story_to_edit(self, idx):
        if idx < 0 or idx >= len(self.stories):
            return
        story = self.stories[idx]
        # Launch AddProtagonistWizard in edit mode
        self.add_protagonist_wizard.set_edit_mode(idx, story)
        self.switch_page('add_protagonist')

    def __init__(self):
        super().__init__()
        self.setWindowTitle('Choose Your Own Adventure')
        self.stacked = QStackedWidget()
        self.setCentralWidget(self.stacked)
        self.main_menu = MainMenu(self.switch_page)
        self.start_game_page = StartGame(self.switch_page, self.start_story)
        self.character_manager = CharacterManager(self.switch_page)
        self.settings = Settings(self.switch_page, self.add_protagonist, self.manage_characters, self.edit_story)
        self.add_protagonist_wizard = AddProtagonistWizard(self.switch_page, self.goto_settings)
        self.game_page = GamePage(self.switch_page)
        self.stacked.addWidget(self.main_menu)
        self.stacked.addWidget(self.start_game_page)
        self.stacked.addWidget(self.settings)
        self.stacked.addWidget(self.add_protagonist_wizard)
        self.stacked.addWidget(self.character_manager)
        self.stacked.addWidget(self.game_page)
        self.stories = load_json(STORIES_PATH)
        self.characters = load_json(CHARACTERS_PATH)
        self.switch_page('main_menu')

    def goto_settings(self):
        self.switch_page('settings')

    def save_new_protagonist(self):
        self.switch_page('settings')

    def switch_page(self, page_name):
        page_map = {
            'main_menu': self.main_menu,
            'start_game': self.start_game_page,
            'settings': self.settings,
            'add_protagonist': self.add_protagonist_wizard,
            'character_manager': self.character_manager,
            'game_page': self.game_page
        }
        widget = page_map.get(page_name, self.main_menu)
        if page_name == 'start_game':
            self.stories = load_json(STORIES_PATH)
            self.start_game_page.refresh(self.stories)
        self.stacked.setCurrentWidget(widget)

    def start_story(self, idx):
        # Always reload latest data
        self.stories = load_json(STORIES_PATH)
        self.characters = load_json(CHARACTERS_PATH)
        print('DEBUG: Loaded stories:', self.stories)
        print('DEBUG: Loaded characters:', self.characters)
        if idx < 0 or idx >= len(self.stories):
            print('DEBUG: Invalid story index:', idx)
            return
        story = self.stories[idx]
        # Pass all characters to GamePage
        self.game_page.start_game(story, self.characters)
        self.switch_page('game_page')

    def add_protagonist(self):
        self.switch_page('add_protagonist')

    def save_new_protagonist(self):
        # TODO: Implement guided protagonist/story creation and save to JSON
        self.switch_page('settings')

# --- GPT-4o Integration Placeholder ---
# In /api/gpt4o.py, implement GPT-4o API call logic for chat responses.
# Use python-dotenv to load API keys securely.

# --- EditStoryDialog ---
from PyQt6.QtWidgets import QDialog, QListWidget, QVBoxLayout, QPushButton, QLabel

class EditStoryDialog(QDialog):
    def __init__(self, stories, select_callback):
        super().__init__()
        self.setWindowTitle('Select Story to Edit')
        self.stories = stories
        self.select_callback = select_callback
        layout = QVBoxLayout()
        self.label = QLabel('Select a story to edit:')
        layout.addWidget(self.label)
        self.list_widget = QListWidget()
        for i, story in enumerate(stories):
            self.list_widget.addItem(story.get('protagonist', f'Unknown {i+1}'))
        layout.addWidget(self.list_widget)
        self.select_btn = QPushButton('Edit Selected')
        layout.addWidget(self.select_btn)
        self.cancel_btn = QPushButton('Cancel')
        layout.addWidget(self.cancel_btn)
        self.setLayout(layout)
        self.select_btn.clicked.connect(self.edit_selected)
        self.cancel_btn.clicked.connect(self.reject)
    def edit_selected(self):
        idx = self.list_widget.currentRow()
        if idx >= 0:
            self.select_callback(idx)
            self.accept()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
