#!/usr/bin/env python
import os
import sys
import json
import subprocess
import time

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QTabWidget, QVBoxLayout,
    QHBoxLayout, QLabel, QLineEdit, QTextEdit, QPushButton, QListWidget,
    QListWidgetItem, QCheckBox, QMessageBox
)
from PyQt5.QtCore import QThread, pyqtSignal

# Global list to keep track of running worker threads
running_workers = []

# ------------------- Agent Runner Logic -------------------
# When invoked with the "--agent-runner" flag, run in agent-runner mode.
def run_agent(prompt, agent_id, debug_mode=False):
    try:
        from interpreter import interpreter
    except ImportError:
        print("Error: The 'interpreter' module is not installed. Please install OpenInterpreter.", flush=True)
        sys.exit(1)
    # Set API key and model.
    api_key = os.environ.get("OPENAI_API_KEY")
    if api_key:
        interpreter.llm.api_key = api_key
    else:
        print("Warning: OPENAI_API_KEY environment variable is not set.", flush=True)
    interpreter.llm.model = "gpt-4o"
    # Reset conversation history.
    interpreter.messages = []
    try:
        # Non-streaming mode: get the complete final output.
        output = interpreter.chat(prompt, display=False, stream=False)
        if debug_mode:
            print(f"[Agent {agent_id}] {output}", flush=True)
        else:
            if isinstance(output, list):
                final_text = " ".join(
                    item.get("content", "").strip()
                    for item in output
                    if isinstance(item, dict) and item.get("role") == "assistant" and "content" in item
                )
            elif isinstance(output, dict) and "content" in output:
                final_text = output["content"]
            else:
                final_text = str(output)
            print(f"[Agent {agent_id}] {final_text}", flush=True)
    except Exception as e:
        print(f"[Agent {agent_id}] Error: {str(e)}", flush=True)

# Check if the script is running in agent-runner mode.
if len(sys.argv) > 1 and sys.argv[1] == "--agent-runner":
    if len(sys.argv) < 4:
        print("Usage: python main_app.py --agent-runner <prompt> <agent_id> [debug_mode]", flush=True)
        sys.exit(1)
    prompt = sys.argv[2]
    agent_id = sys.argv[3]
    debug_mode = False
    if len(sys.argv) >= 5 and sys.argv[4].lower() == "true":
        debug_mode = True
    run_agent(prompt, agent_id, debug_mode)
    sys.exit(0)

# ------------------- Persistence Functions -------------------
AGENTS_FILE = "agents.json"

def load_agents():
    if os.path.exists(AGENTS_FILE):
        try:
            with open(AGENTS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print("Error loading agents:", e)
    return []

def save_agents(agents):
    try:
        with open(AGENTS_FILE, "w", encoding="utf-8") as f:
            json.dump(agents, f, indent=2)
    except Exception as e:
        print("Error saving agents:", e)

# ------------------- AgentProcessWorker -------------------
class AgentProcessWorker(QThread):
    output_signal = pyqtSignal(str)
    finished_signal = pyqtSignal()
    
    def __init__(self, prompt, agent_id, debug_mode=False, parent=None):
        super().__init__(parent)
        self.prompt = prompt
        self.agent_id = agent_id
        self.debug_mode = debug_mode
        self.process = None

    def run(self):
        global running_workers
        running_workers.append(self)
        command = [
            sys.executable, sys.argv[0], "--agent-runner",
            self.prompt,
            str(self.agent_id),
            str(self.debug_mode)
        ]
        self.process = subprocess.Popen(
            command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
        )
        for line in self.process.stdout:
            self.output_signal.emit(line.strip())
        self.process.wait()
        running_workers.remove(self)
        self.finished_signal.emit()

# ------------------- Agent Manager Tab -------------------
class AgentManagerTab(QWidget):
    agentsUpdated = pyqtSignal(list)  # Emit updated agents list
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.agents = load_agents()  # Each agent is a dict: {"id": int, "name": str, "purpose": str}
        self.next_id = max([a["id"] for a in self.agents], default=0) + 1
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # Input fields for Agent Name and Purpose.
        form_layout = QHBoxLayout()
        self.name_label = QLabel("Agent Name:")
        form_layout.addWidget(self.name_label)
        self.name_input = QLineEdit(self)
        form_layout.addWidget(self.name_input)
        self.purpose_label = QLabel("Purpose:")
        form_layout.addWidget(self.purpose_label)
        self.purpose_input = QLineEdit(self)
        form_layout.addWidget(self.purpose_input)
        layout.addLayout(form_layout)

        # Buttons for add, edit, delete, and load samples.
        btn_layout = QHBoxLayout()
        self.add_button = QPushButton("Add Agent")
        self.add_button.clicked.connect(self.add_agent)
        btn_layout.addWidget(self.add_button)
        self.edit_button = QPushButton("Edit Selected")
        self.edit_button.clicked.connect(self.edit_agent)
        btn_layout.addWidget(self.edit_button)
        self.delete_button = QPushButton("Delete Selected")
        self.delete_button.clicked.connect(self.delete_agent)
        btn_layout.addWidget(self.delete_button)
        self.load_samples_button = QPushButton("Load Sample Agents")
        self.load_samples_button.clicked.connect(self.load_sample_agents)
        btn_layout.addWidget(self.load_samples_button)
        layout.addLayout(btn_layout)

        # List of agents.
        self.agent_list = QListWidget(self)
        layout.addWidget(self.agent_list)
        self.refresh_agent_list()

    def refresh_agent_list(self):
        self.agent_list.clear()
        for agent in self.agents:
            item_text = f"{agent['name']} - {agent['purpose']}"
            item = QListWidgetItem(item_text)
            item.setData(1, agent)
            self.agent_list.addItem(item)
        save_agents(self.agents)
        self.agentsUpdated.emit(self.agents)

    def add_agent(self):
        name = self.name_input.text().strip()
        purpose = self.purpose_input.text().strip()
        if not name:
            QMessageBox.warning(self, "Input Error", "Agent Name is required.")
            return
        agent = {"id": self.next_id, "name": name, "purpose": purpose}
        self.agents.append(agent)
        self.next_id += 1
        self.refresh_agent_list()
        self.name_input.clear()
        self.purpose_input.clear()

    def edit_agent(self):
        selected = self.agent_list.currentItem()
        if not selected:
            QMessageBox.warning(self, "Selection Error", "Please select an agent to edit.")
            return
        agent = selected.data(1)
        self.name_input.setText(agent["name"])
        self.purpose_input.setText(agent["purpose"])
        self.agents = [a for a in self.agents if a["id"] != agent["id"]]
        self.refresh_agent_list()

    def delete_agent(self):
        selected = self.agent_list.currentItem()
        if not selected:
            QMessageBox.warning(self, "Selection Error", "Please select an agent to delete.")
            return
        agent = selected.data(1)
        self.agents = [a for a in self.agents if a["id"] != agent["id"]]
        self.refresh_agent_list()

    def load_sample_agents(self):
        sample_agents = [
            {"id": self.next_id + i, "name": name, "purpose": purpose}
            for i, (name, purpose) in enumerate([
                ("Data Cleaner", "Clean and preprocess raw data"),
                ("Data Visualizer", "Generate charts and graphs"),
                ("SQL Query Optimizer", "Write and optimize SQL queries"),
                ("Data Ingestor", "Import data from various sources"),
                ("Report Generator", "Create summary reports"),
                ("Statistical Analyzer", "Perform statistical tests"),
                ("Trend Forecaster", "Forecast trends using time series analysis"),
                ("Data Validator", "Validate data quality and integrity"),
                ("ETL Orchestrator", "Coordinate ETL processes"),
                ("Data Transformer", "Transform data formats and structures"),
                ("KPI Tracker", "Monitor key performance indicators"),
                ("Anomaly Detector", "Detect anomalies in datasets"),
                ("Dashboard Builder", "Create interactive dashboards"),
                ("Pivot Table Creator", "Generate pivot tables"),
                ("Data Aggregator", "Aggregate data for summaries"),
                ("Predictive Modeler", "Build predictive models"),
                ("Outlier Remover", "Identify and remove outliers"),
                ("Data Enricher", "Enhance data with external sources"),
                ("Data Miner", "Mine data for patterns"),
                ("Sentiment Analyzer", "Analyze sentiment in text"),
                ("Data Exporter", "Export data to various formats"),
                ("Data Integrator", "Integrate data from multiple systems"),
                ("SQL Schema Designer", "Design database schemas"),
                ("Data Quality Checker", "Monitor data quality metrics"),
                ("Automated Reporter", "Automate report generation"),
                ("Trend Analyzer", "Analyze trends and seasonality"),
                ("Data Sampler", "Generate representative data samples"),
                ("Correlation Analyzer", "Compute correlations between variables"),
                ("Forecast Evaluator", "Evaluate forecast accuracy"),
                ("Data Storyteller", "Narrate insights from data")
            ])
        ]
        self.agents.extend(sample_agents)
        self.next_id += len(sample_agents)
        self.refresh_agent_list()

    def get_agents(self):
        return self.agents

# ------------------- Workflow Executor Tab -------------------
class WorkflowExecutorTab(QWidget):
    def __init__(self, agent_manager_tab, parent=None):
        super().__init__(parent)
        self.agent_manager_tab = agent_manager_tab
        self.init_ui()
        self.agents_to_run = []
        self.current_agent_index = 0
        self.current_worker = None
        self.agent_manager_tab.agentsUpdated.connect(self.refresh_agent_list)

    def init_ui(self):
        layout = QVBoxLayout(self)

        self.instruction_label = QLabel("Select agents (Ctrl+click or Shift+click) and enter a task prompt:")
        layout.addWidget(self.instruction_label)

        self.workflow_agent_list = QListWidget(self)
        self.workflow_agent_list.setSelectionMode(QListWidget.MultiSelection)
        layout.addWidget(self.workflow_agent_list)
        self.refresh_agent_list()

        self.task_label = QLabel("Task Prompt:")
        layout.addWidget(self.task_label)
        self.task_input = QLineEdit(self)
        layout.addWidget(self.task_input)

        self.debug_checkbox = QCheckBox("Debug Mode")
        layout.addWidget(self.debug_checkbox)

        self.run_button = QPushButton("Run Workflow Sequentially")
        self.run_button.clicked.connect(self.run_workflow)
        layout.addWidget(self.run_button)

        self.output_display = QTextEdit(self)
        self.output_display.setReadOnly(True)
        layout.addWidget(self.output_display)

    def refresh_agent_list(self):
        self.workflow_agent_list.clear()
        agents = self.agent_manager_tab.get_agents()
        for agent in agents:
            item_text = f"{agent['name']} - {agent['purpose']}"
            item = QListWidgetItem(item_text)
            item.setData(1, agent)
            self.workflow_agent_list.addItem(item)

    def run_workflow(self):
        selected_items = self.workflow_agent_list.selectedItems()
        if not selected_items:
            self.output_display.append("No agents selected.")
            return
        task_prompt = self.task_input.text().strip()
        if not task_prompt:
            self.output_display.append("Please enter a task prompt.")
            return
        self.agents_to_run = [item.data(1) for item in selected_items]
        self.current_agent_index = 0
        self.output_display.append("Starting workflow...\n")
        self.run_next_agent(task_prompt)

    def run_next_agent(self, task_prompt):
        if self.current_agent_index < len(self.agents_to_run):
            agent = self.agents_to_run[self.current_agent_index]
            self.current_agent_index += 1
            combined_prompt = f"Agent {agent['name']} (Purpose: {agent['purpose']})\nTask: {task_prompt}"
            self.output_display.append(f"> Running Agent {agent['id']} with prompt:\n{combined_prompt}\n")
            self.current_worker = AgentProcessWorker(combined_prompt, agent['id'], debug_mode=self.debug_checkbox.isChecked())
            self.current_worker.output_signal.connect(self.handle_output)
            self.current_worker.finished_signal.connect(lambda: self.run_next_agent(task_prompt))
            self.current_worker.start()
        else:
            self.output_display.append("\nWorkflow complete.")

    def handle_output(self, text):
        self.output_display.append(text)

# ------------------- Main Window -------------------
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Agent Workflow Tool")
        self.setGeometry(100, 100, 900, 700)
        self.init_ui()

    def init_ui(self):
        self.tabs = QTabWidget(self)
        self.setCentralWidget(self.tabs)

        self.agent_manager_tab = AgentManagerTab(self)
        self.tabs.addTab(self.agent_manager_tab, "Agent Manager")

        self.workflow_executor_tab = WorkflowExecutorTab(self.agent_manager_tab, self)
        self.tabs.addTab(self.workflow_executor_tab, "Workflow Executor")

    def closeEvent(self, event):
        # Wait for any running worker threads before closing.
        global running_workers
        for worker in running_workers:
            if worker.isRunning():
                worker.wait()
        event.accept()

# ------------------- Main Application Entry Point -------------------
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())
