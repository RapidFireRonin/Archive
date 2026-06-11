# main.py

import sys
import os
import json
import logging
from dotenv import load_dotenv
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTextEdit, QLineEdit, QPushButton, QLabel, QStatusBar, QMessageBox,
    QTabWidget, QListWidget, QListWidgetItem, QInputDialog,
    QDialog, QFormLayout, QDialogButtonBox, QPlainTextEdit,
    QCheckBox, QComboBox
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont

from tool_manager import ToolManager
from kokoro_handler import KokoroManager

load_dotenv()

# --- Conversation Manager (Modified to be more flexible) ---
class ConversationManager:
    """Manages the chat history with a dynamic system prompt."""
    def __init__(self, system_prompt: str):
        # The system prompt is now passed in during creation.
        self.system_prompt = system_prompt
        self.clear()

    def clear(self):
        """Resets the conversation to the initial system prompt."""
        self.messages = [{"role": "system", "content": self.system_prompt}]

    def add_user_message(self, content: str):
        self.messages.append({"role": "user", "content": content})

    def add_message(self, message_dict: dict):
        self.messages.append(message_dict)

    def get_history(self):
        return self.messages

# --- AI Worker (Unchanged) ---
class AIWorker(QThread):
    # This class is unchanged from the previous version
    response_ready = pyqtSignal(str)
    status_update = pyqtSignal(str)
    intermediary_step = pyqtSignal(dict)
    def __init__(self, api_key: str, tool_manager: ToolManager, active_tool_set: str, conversation_manager: ConversationManager):
        super().__init__(); self.api_key = api_key; self.tool_manager = tool_manager; self.active_tool_set = active_tool_set; self.conversation_manager = conversation_manager; self.client = None
    def run(self):
        try:
            from openai import OpenAI; self.client = OpenAI(api_key=self.api_key)
        except ImportError: self.response_ready.emit("Error: 'openai' library not installed."); return
        tool_schemas = self._generate_schemas(); messages = self.conversation_manager.get_history(); logging.info(f"Starting turn. Active set: '{self.active_tool_set}'. Tools: {len(tool_schemas)}")
        MAX_STEPS = 20
        try:
            for i in range(MAX_STEPS):
                self.status_update.emit(f"AI is thinking... (Step {i+1})"); response = self.client.chat.completions.create(model="gpt-4o", messages=messages, tools=tool_schemas, tool_choice="auto" if tool_schemas else "none"); response_message = response.choices[0].message
                if not response_message.tool_calls:
                    final_response = response_message.content or "Task finished."; self.conversation_manager.add_message({"role": "assistant", "content": final_response}); logging.info(f"AI Final Response: {final_response}"); self.response_ready.emit(final_response); return
                self.conversation_manager.add_message(response_message)
                for tool_call in response_message.tool_calls:
                    function_name, function_response, tool_call_str = tool_call.function.name, "", "";
                    try:
                        function_args = json.loads(tool_call.function.arguments); tool_call_str = f"{function_name}({', '.join(f'{k}={v}' for k, v in function_args.items())})"; logging.info(f"Tool Call: {tool_call_str}"); function_response = self.tool_manager.execute_tool(function_name, function_args)
                    except Exception as e:
                        tool_call_str = f"{function_name}(...)"; logging.error(f"Error executing tool '{function_name}': {e}", exc_info=True); function_response = f"Error: {e}"; self.status_update.emit(f"Tool Error: {function_response}")
                    self.intermediary_step.emit({"tool_call": tool_call_str, "tool_output": str(function_response)}); self.conversation_manager.add_message({"tool_call_id": tool_call.id, "role": "tool", "name": function_name, "content": str(function_response)})
            self.response_ready.emit("Task timed out.")
        except Exception as e: logging.error(f"API or critical error: {e}", exc_info=True); self.response_ready.emit(f"An error occurred: {e}")
        finally: self.status_update.emit("Ready")
    def _generate_schemas(self):
        schemas = []
        for tool_def in self.tool_manager.get_tools_for_set(self.active_tool_set):
            if 'name' in tool_def and 'description' in tool_def and 'parameters' in tool_def: schemas.append({"type": "function", "function": {"name": tool_def['name'], "description": tool_def['description'], "parameters": tool_def['parameters']}})
        return schemas

# --- EditToolDialog (Unchanged) ---
class EditToolDialog(QDialog):
    # This class is unchanged
    def __init__(self, tool_data=None, parent=None):
        super().__init__(parent); self.setWindowTitle("Edit Tool" if tool_data else "Add New Tool")
        layout = QFormLayout(self)
        self.name_edit = QLineEdit(tool_data['name'] if tool_data else "")
        self.description_edit = QTextEdit(tool_data['description'] if tool_data else ""); self.description_edit.setFixedHeight(60)
        self.code_edit = QPlainTextEdit(tool_data['code'] if tool_data else "def new_tool_name(param1: str):\n    \"\"\"Docstring description.\n\n    Args:\n        param1 (str): Param description.\n    \"\"\"\n    return 'Success!'")
        self.code_edit.setFont(QFont("Courier New", 10)); self.code_edit.setMinimumSize(600, 400)
        layout.addRow("Name:", self.name_edit); layout.addRow("Description:", self.description_edit); layout.addRow("Code:", self.code_edit)
        self.button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel); self.button_box.accepted.connect(self.accept); self.button_box.rejected.connect(self.reject)
        layout.addRow(self.button_box)
    def get_data(self): return {"name": self.name_edit.text().strip(), "description": self.description_edit.toPlainText().strip(), "code": self.code_edit.toPlainText()}

# --- Main UI (Rewritten with Custom Prompt) ---
class AutomationToolUI(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle("Dynamic AI Agent Platform"); self.setGeometry(100, 100, 1200, 800)
        self.api_key = os.getenv("OPENAI_API_KEY");
        if not self.api_key: QMessageBox.critical(self, "Fatal Error", "OPENAI_API_KEY not set in .env file."); sys.exit(1)
        
        self.tool_manager = ToolManager()
        self.is_ai_running = False

        # --- FIX 1: DEFINE THE BASE SYSTEM PROMPT ---
        self.base_system_prompt = (
            "You are a helpful and meticulous AI assistant designed to control a user's WINDOWS PC (NOT UNIX) computer. "
            "Your available tools are Python functions. You must think step-by-step and use your "
            "tools to achieve the user's goals. After every action, you should consider using the "
            "'get_current_system_state' tool to verify the outcome of your action before proceeding."
        )
        
        # We no longer create a single ConversationManager here. It will be created
        # on-demand with the correct combined prompt in on_submit and on_new_chat.
        self.conversation_manager = None

        self.kokoro_manager = KokoroManager(); self.kokoro_manager.status_update.connect(self.update_status_bar); self.kokoro_manager.error.connect(lambda msg: QMessageBox.warning(self, "TTS Error", msg))
        
        self.tabs = QTabWidget(); self.setCentralWidget(self.tabs)
        self._create_agent_tab(); self._create_library_tab()
        self.setStatusBar(QStatusBar(self)); self.refresh_all_displays(); self.update_status_bar("Ready")

    def _create_agent_tab(self):
        # This function is unchanged
        self.agent_tab = QWidget(); self.tabs.addTab(self.agent_tab, "AI Agent"); main_layout = QHBoxLayout(self.agent_tab)
        chat_layout = QVBoxLayout(); tool_set_layout = QHBoxLayout(); tool_set_layout.addWidget(QLabel("<b>Active Tool Set:</b>"))
        self.tool_set_combo = QComboBox(); self.tool_set_combo.currentTextChanged.connect(self.on_active_tool_set_changed)
        tool_set_layout.addWidget(self.tool_set_combo); chat_layout.addLayout(tool_set_layout)
        self.conversation_display = QTextEdit(); self.conversation_display.setReadOnly(True); chat_layout.addWidget(self.conversation_display)
        tts_layout = QHBoxLayout(); self.tts_checkbox = QCheckBox("Enable TTS"); self.tts_voice_dropdown = QComboBox()
        if self.kokoro_manager.is_available(): self.tts_voice_dropdown.addItems(self.kokoro_manager.get_available_voices())
        else: self.tts_checkbox.setText("TTS Disabled"); self.tts_checkbox.setEnabled(False); self.tts_voice_dropdown.setEnabled(False)
        tts_layout.addWidget(self.tts_checkbox); tts_layout.addWidget(self.tts_voice_dropdown); chat_layout.addLayout(tts_layout)
        self.user_input = QLineEdit(); self.user_input.setPlaceholderText("Enter your command here..."); self.user_input.returnPressed.connect(self.on_submit)
        chat_layout.addWidget(self.user_input); control_layout = QHBoxLayout(); new_chat_button = QPushButton("Clear"); new_chat_button.clicked.connect(self.on_new_chat)
        self.submit_button = QPushButton("Send"); self.submit_button.clicked.connect(self.on_submit)
        control_layout.addWidget(new_chat_button); control_layout.addWidget(self.submit_button); chat_layout.addLayout(control_layout)
        tools_display_layout = QVBoxLayout(); tools_display_layout.addWidget(QLabel("<b>Tools in Active Set</b>"))
        self.agent_tools_display = QTextEdit(); self.agent_tools_display.setReadOnly(True); tools_display_layout.addWidget(self.agent_tools_display)
        main_layout.addLayout(chat_layout, 3); main_layout.addLayout(tools_display_layout, 1)

    def _create_library_tab(self):
        """Creates the tool library management tab."""
        self.library_tab = QWidget(); self.tabs.addTab(self.library_tab, "Tool Library Manager"); library_layout = QHBoxLayout(self.library_tab)
        
        # Panel 1: Tool Sets and Prompt Editor
        sets_panel = QVBoxLayout(); sets_panel.addWidget(QLabel("<b>Tool Sets</b>"))
        self.sets_list = QListWidget(); self.sets_list.itemClicked.connect(self.on_tool_set_selected)
        sets_panel.addWidget(self.sets_list)

        # --- FIX 2: ADD THE PROMPT EDITOR TO THE UI ---
        sets_panel.addWidget(QLabel("<b>Custom System Prompt for Set:</b>"))
        self.prompt_edit = QTextEdit(); self.prompt_edit.setPlaceholderText("Add specific instructions for this tool set here...")
        self.prompt_edit.textChanged.connect(self.on_prompt_changed)
        sets_panel.addWidget(self.prompt_edit)

        sets_buttons = QHBoxLayout(); new_set_btn = QPushButton("New"); new_set_btn.clicked.connect(self.new_tool_set)
        del_set_btn = QPushButton("Delete"); del_set_btn.clicked.connect(self.delete_tool_set); sets_buttons.addWidget(new_set_btn); sets_buttons.addWidget(del_set_btn)
        sets_panel.addLayout(sets_buttons)
        
        # Panel 2: Master Tool Library
        master_panel = QVBoxLayout(); master_panel.addWidget(QLabel("<b>Master Tool Library</b>")); self.master_list = QListWidget(); self.master_list.itemChanged.connect(self.on_tool_toggled)
        master_panel.addWidget(self.master_list); master_buttons = QHBoxLayout(); new_tool_btn = QPushButton("Add New"); new_tool_btn.clicked.connect(self.add_new_tool)
        edit_tool_btn = QPushButton("Edit"); edit_tool_btn.clicked.connect(self.edit_tool); del_tool_btn = QPushButton("Delete"); del_tool_btn.clicked.connect(self.delete_tool)
        master_buttons.addWidget(new_tool_btn); master_buttons.addWidget(edit_tool_btn); master_buttons.addWidget(del_tool_btn); master_panel.addLayout(master_buttons)

        library_layout.addLayout(sets_panel, 1); library_layout.addLayout(master_panel, 2)

    def refresh_all_displays(self):
        # This function is unchanged
        current_set = self.sets_list.currentItem().text() if self.sets_list.currentItem() else None
        self.sets_list.blockSignals(True); self.sets_list.clear(); self.sets_list.addItems(self.tool_manager.tool_sets.keys()); self.sets_list.blockSignals(False)
        if current_set and self.sets_list.findItems(current_set, Qt.MatchExactly): self.sets_list.setCurrentItem(self.sets_list.findItems(current_set, Qt.MatchExactly)[0])
        elif self.sets_list.count() > 0: self.sets_list.setCurrentItem(self.sets_list.item(0))
        self.on_tool_set_selected(self.sets_list.currentItem())
        self.tool_set_combo.blockSignals(True); self.tool_set_combo.clear(); self.tool_set_combo.addItems(self.tool_manager.tool_sets.keys())
        if self.sets_list.currentItem(): self.tool_set_combo.setCurrentText(self.sets_list.currentItem().text())
        self.tool_set_combo.blockSignals(False); self.update_agent_tool_display()

    def on_tool_set_selected(self, item):
        """Updates both the tool checkboxes and the prompt editor."""
        self.master_list.blockSignals(True)
        self.prompt_edit.blockSignals(True)

        if not item: 
            self.master_list.clear()
            self.prompt_edit.clear()
            self.prompt_edit.setEnabled(False)
        else:
            self.prompt_edit.setEnabled(True)
            set_name = item.text()
            tool_set_data = self.tool_manager.tool_sets.get(set_name, {})
            enabled_tools = tool_set_data.get("enabled_tools", [])
            custom_prompt = tool_set_data.get("system_prompt", "") # Get the custom prompt
            
            self.prompt_edit.setText(custom_prompt) # Display it
            
            self.master_list.clear()
            for tool in self.tool_manager.master_tool_list:
                list_item = QListWidgetItem(tool['name']); list_item.setFlags(list_item.flags() | Qt.ItemIsUserCheckable); list_item.setCheckState(Qt.Checked if tool['name'] in enabled_tools else Qt.Unchecked)
                self.master_list.addItem(list_item)
        
        self.master_list.blockSignals(False)
        self.prompt_edit.blockSignals(False)

    def on_tool_toggled(self, item):
        # This function is unchanged
        current_set_item = self.sets_list.currentItem();
        if not current_set_item: return
        set_name = current_set_item.text()
        enabled_tools = [self.master_list.item(i).text() for i in range(self.master_list.count()) if self.master_list.item(i).checkState() == Qt.Checked]
        self.tool_manager.tool_sets[set_name]['enabled_tools'] = enabled_tools; self.tool_manager.save_library(); self.update_agent_tool_display()
    
    # --- FIX 3: NEW SLOT TO HANDLE SAVING THE PROMPT AS THE USER TYPES ---
    def on_prompt_changed(self):
        """Saves the custom system prompt automatically on text change."""
        current_set_item = self.sets_list.currentItem()
        if not current_set_item: return
        set_name = current_set_item.text()
        
        # Ensure the 'system_prompt' key exists
        if set_name in self.tool_manager.tool_sets:
            self.tool_manager.tool_sets[set_name]['system_prompt'] = self.prompt_edit.toPlainText()
            self.tool_manager.save_library()

    def on_active_tool_set_changed(self, set_name):
        # When switching sets in the chat, clear the conversation to apply the new prompt
        self.on_new_chat()
        self.update_agent_tool_display()

    def update_agent_tool_display(self):
        # This function is unchanged
        set_name = self.tool_set_combo.currentText(); self.agent_tools_display.clear()
        if set_name:
            html_content = "".join([f"<b>{t['name']}</b><p><i>{t['description']}</i></p><hr>" for t in self.tool_manager.get_tools_for_set(set_name)])
            self.agent_tools_display.setHtml(html_content)

    def new_tool_set(self):
        """Creates a new tool set with the required system_prompt field."""
        text, ok = QInputDialog.getText(self, 'New Tool Set', 'Enter name:');
        if ok and text and text not in self.tool_manager.tool_sets:
            self.tool_manager.tool_sets[text] = {"description": "", "enabled_tools": [], "system_prompt": ""} # Add new field
            self.tool_manager.save_library(); self.refresh_all_displays()

    # The other library functions (delete_tool_set, add_new_tool, etc.) are unchanged
    def delete_tool_set(self):
        item = self.sets_list.currentItem();
        if item and QMessageBox.question(self, "Confirm", f"Delete '{item.text()}'?") == QMessageBox.Yes: del self.tool_manager.tool_sets[item.text()]; self.tool_manager.save_library(); self.refresh_all_displays()
    def add_new_tool(self):
        dialog = EditToolDialog(parent=self)
        if dialog.exec_():
            data = dialog.get_data();
            if not data['name']: QMessageBox.warning(self, "Error", "Tool name cannot be empty."); return
            if self.tool_manager.get_tool_by_name(data['name']): QMessageBox.warning(self, "Error", "A tool with this name already exists."); return
            try: self.tool_manager.add_or_update_tool(**data); self.refresh_all_displays()
            except ValueError as e: QMessageBox.critical(self, "Syntax Error", str(e))
    def edit_tool(self):
        item = self.master_list.currentItem();
        if not item: return
        tool_data = self.tool_manager.get_tool_by_name(item.text())
        dialog = EditToolDialog(tool_data, self)
        if dialog.exec_():
            data = dialog.get_data()
            if tool_data['name'] != data['name']: QMessageBox.warning(self, "Error", "Renaming is not supported."); return
            try: self.tool_manager.add_or_update_tool(**data); self.refresh_all_displays()
            except ValueError as e: QMessageBox.critical(self, "Syntax Error", str(e))
    def delete_tool(self):
        item = self.master_list.currentItem();
        if item and QMessageBox.question(self, "Confirm", f"Delete '{item.text()}'?") == QMessageBox.Yes: self.tool_manager.delete_tool(item.text()); self.refresh_all_displays()
    def update_status_bar(self, message: str): self.statusBar().showMessage(message)

    def _get_combined_prompt(self):
        """Constructs the final system prompt from the base and custom parts."""
        active_set_name = self.tool_set_combo.currentText()
        custom_prompt = self.tool_manager.tool_sets.get(active_set_name, {}).get("system_prompt", "")
        if custom_prompt:
            return f"{self.base_system_prompt}\n\n--- CUSTOM INSTRUCTIONS FOR THIS TASK ---\n{custom_prompt}"
        return self.base_system_prompt

    def on_new_chat(self):
        """Clears the conversation and re-initializes with the correct prompt."""
        if self.is_ai_running: return
        self.conversation_manager = ConversationManager(self._get_combined_prompt())
        self.conversation_display.clear()
        self.update_status_bar("Conversation cleared.")

    def on_submit(self):
        if self.is_ai_running: return
        user_prompt = self.user_input.text()
        if not user_prompt: return
            
        # --- FIX 4: ENSURE CONVERSATION MANAGER IS CREATED/RESET WITH THE LATEST PROMPT ---
        if self.conversation_manager is None or self.conversation_manager.get_history() == []:
            self.on_new_chat()

        self.is_ai_running = True; self.submit_button.setEnabled(False)
        self.conversation_display.append(f"<b>You:</b> {user_prompt}"); self.user_input.clear(); QApplication.processEvents()
        
        self.conversation_manager.add_user_message(user_prompt)
        self.worker = AIWorker(self.api_key, self.tool_manager, self.tool_set_combo.currentText(), self.conversation_manager)
        self.worker.intermediary_step.connect(self.display_intermediary_step)
        self.worker.status_update.connect(self.update_status_bar); self.worker.response_ready.connect(self.handle_ai_response); self.worker.finished.connect(self.on_worker_finished)
        self.worker.start()

    def on_worker_finished(self):
        self.is_ai_running = False; self.submit_button.setEnabled(True)
        if "playing" not in self.statusBar().currentMessage().lower(): self.update_status_bar("Ready")

    def handle_ai_response(self, response: str):
        self.conversation_display.append(f"<b>AI:</b> {response}")
        if self.tts_checkbox.isChecked() and self.kokoro_manager.is_available(): self.kokoro_manager.speak(response, self.tts_voice_dropdown.currentText())
        
    def display_intermediary_step(self, step_data: dict):
        tool_call, tool_output = step_data.get("tool_call", ""), step_data.get("tool_output", "")
        try: formatted_output = json.dumps(json.loads(tool_output), indent=2)
        except (json.JSONDecodeError, TypeError): formatted_output = tool_output
        html_content = f"""<div style='background-color: #f0f0f0; padding: 10px; border-radius: 5px; margin-top: 10px;'>
            <p><i><b>Tool Call:</b> {tool_call}</i></p><b>Tool Output:</b>
            <pre style='white-space: pre-wrap; word-wrap: break-word;'>{formatted_output}</pre></div>"""
        self.conversation_display.append(html_content)

if __name__ == "__main__":
    logging.basicConfig(filename='log.txt', level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s', datefmt='%Y-%m-%d %H:%M:%S', filemode='w')
    app = QApplication(sys.argv)
    main_window = AutomationToolUI()
    main_window.show()
    sys.exit(app.exec_())