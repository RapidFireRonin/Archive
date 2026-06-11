from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QTableWidget, QTableWidgetItem,
    QPushButton, QLabel, QLineEdit, QTextEdit, QComboBox, QListWidget, QListWidgetItem,
    QDialog, QDialogButtonBox, QFormLayout, QScrollArea, QFrame, QSplitter,
    QMessageBox, QFileDialog, QProgressBar, QGroupBox, QCheckBox, QSpinBox
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt6.QtGui import QFont, QColor, QPalette
from typing import Dict, List, Any, Optional
import json
from datetime import datetime
from agent_creator import AgentCreator, AgentTemplate

class AgentCreatorDialog(QDialog):
    """Dialog for creating new agent templates"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Create New Agent Template")
        self.setModal(True)
        self.resize(600, 700)
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        # Form layout
        form_layout = QFormLayout()
        
        # Basic information
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Enter agent name...")
        form_layout.addRow("Name:", self.name_input)
        
        self.description_input = QLineEdit()
        self.description_input.setPlaceholderText("Brief description of the agent...")
        form_layout.addRow("Description:", self.description_input)
        
        self.specialization_input = QComboBox()
        self.specialization_input.setEditable(True)
        self.specialization_input.addItems([
            "development", "data_analysis", "security", "system_administration",
            "testing", "deployment", "monitoring", "automation", "custom"
        ])
        form_layout.addRow("Specialization:", self.specialization_input)
        
        layout.addLayout(form_layout)
        
        # Capabilities
        capabilities_group = QGroupBox("Capabilities")
        capabilities_layout = QVBoxLayout()
        
        self.capabilities_input = QTextEdit()
        self.capabilities_input.setPlaceholderText("Enter capabilities, one per line...")
        self.capabilities_input.setMaximumHeight(100)
        capabilities_layout.addWidget(self.capabilities_input)
        
        capabilities_group.setLayout(capabilities_layout)
        layout.addWidget(capabilities_group)
        
        # System Prompt
        prompt_group = QGroupBox("System Prompt")
        prompt_layout = QVBoxLayout()
        
        self.system_prompt_input = QTextEdit()
        self.system_prompt_input.setPlaceholderText("Enter the system prompt for this agent...")
        self.system_prompt_input.setMinimumHeight(200)
        prompt_layout.addWidget(self.system_prompt_input)
        
        prompt_group.setLayout(prompt_layout)
        layout.addWidget(prompt_group)
        
        # Retry Patterns and Solutions
        retry_group = QGroupBox("Retry Configuration")
        retry_layout = QVBoxLayout()
        
        retry_label = QLabel("Retry Patterns (JSON format):")
        retry_layout.addWidget(retry_label)
        
        self.retry_patterns_input = QTextEdit()
        self.retry_patterns_input.setPlaceholderText('{\n  "error_type": ["pattern1", "pattern2"]\n}')
        self.retry_patterns_input.setMaximumHeight(80)
        retry_layout.addWidget(self.retry_patterns_input)
        
        solutions_label = QLabel("Retry Solutions (JSON format):")
        retry_layout.addWidget(solutions_label)
        
        self.retry_solutions_input = QTextEdit()
        self.retry_solutions_input.setPlaceholderText('{\n  "error_type": ["solution1", "solution2"]\n}')
        self.retry_solutions_input.setMaximumHeight(80)
        retry_layout.addWidget(self.retry_solutions_input)
        
        retry_group.setLayout(retry_layout)
        layout.addWidget(retry_group)
        
        # Buttons
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
        
        self.setLayout(layout)
    
    def get_agent_data(self) -> Dict[str, Any]:
        """Get the agent data from the form"""
        try:
            retry_patterns = json.loads(self.retry_patterns_input.toPlainText() or "{}")
            retry_solutions = json.loads(self.retry_solutions_input.toPlainText() or "{}")
        except json.JSONDecodeError:
            retry_patterns = {}
            retry_solutions = {}
        
        capabilities = [cap.strip() for cap in self.capabilities_input.toPlainText().split('\n') if cap.strip()]
        
        return {
            "name": self.name_input.text().strip(),
            "description": self.description_input.text().strip(),
            "specialization": self.specialization_input.currentText().strip(),
            "capabilities": capabilities,
            "system_prompt": self.system_prompt_input.toPlainText().strip(),
            "retry_patterns": retry_patterns,
            "retry_solutions": retry_solutions
        }
    


class AgentEditDialog(QDialog):
    """Dialog for editing existing agent templates"""
    
    def __init__(self, agent_template: AgentTemplate, parent=None):
        super().__init__(parent)
        self.agent_template = agent_template
        self.original_name = agent_template.name
        self.setWindowTitle(f"Edit Agent: {agent_template.name}")
        self.setModal(True)
        self.resize(600, 700)
        self.init_ui()
        self.populate_fields()
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        # Form layout
        form_layout = QFormLayout()
        
        # Basic information
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Enter agent name...")
        form_layout.addRow("Name:", self.name_input)
        
        self.description_input = QLineEdit()
        self.description_input.setPlaceholderText("Brief description of the agent...")
        form_layout.addRow("Description:", self.description_input)
        
        self.specialization_input = QComboBox()
        self.specialization_input.setEditable(True)
        self.specialization_input.addItems([
            "development", "data_analysis", "security", "system_administration",
            "testing", "deployment", "monitoring", "automation", "custom"
        ])
        form_layout.addRow("Specialization:", self.specialization_input)
        
        layout.addLayout(form_layout)
        
        # Capabilities
        capabilities_group = QGroupBox("Capabilities")
        capabilities_layout = QVBoxLayout()
        
        self.capabilities_input = QTextEdit()
        self.capabilities_input.setPlaceholderText("Enter capabilities, one per line...")
        self.capabilities_input.setMaximumHeight(100)
        capabilities_layout.addWidget(self.capabilities_input)
        
        capabilities_group.setLayout(capabilities_layout)
        layout.addWidget(capabilities_group)
        
        # System Prompt
        prompt_group = QGroupBox("System Prompt")
        prompt_layout = QVBoxLayout()
        
        self.system_prompt_input = QTextEdit()
        self.system_prompt_input.setPlaceholderText("Enter the system prompt for this agent...")
        self.system_prompt_input.setMinimumHeight(200)
        prompt_layout.addWidget(self.system_prompt_input)
        
        prompt_group.setLayout(prompt_layout)
        layout.addWidget(prompt_group)
        
        # Retry Patterns and Solutions
        retry_group = QGroupBox("Retry Configuration")
        retry_layout = QVBoxLayout()
        
        retry_label = QLabel("Retry Patterns (JSON format):")
        retry_layout.addWidget(retry_label)
        
        self.retry_patterns_input = QTextEdit()
        self.retry_patterns_input.setPlaceholderText('{\n  "error_type": ["pattern1", "pattern2"]\n}')
        self.retry_patterns_input.setMaximumHeight(80)
        retry_layout.addWidget(self.retry_patterns_input)
        
        solutions_label = QLabel("Retry Solutions (JSON format):")
        retry_layout.addWidget(solutions_label)
        
        self.retry_solutions_input = QTextEdit()
        self.retry_solutions_input.setPlaceholderText('{\n  "error_type": ["solution1", "solution2"]\n}')
        self.retry_solutions_input.setMaximumHeight(80)
        retry_layout.addWidget(self.retry_solutions_input)
        
        retry_group.setLayout(retry_layout)
        layout.addWidget(retry_group)
        
        # Buttons
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
        
        self.setLayout(layout)
    
    def populate_fields(self):
        """Populate the form fields with existing agent data"""
        self.name_input.setText(self.agent_template.name)
        self.description_input.setText(self.agent_template.description)
        self.specialization_input.setCurrentText(self.agent_template.specialization)
        self.capabilities_input.setPlainText('\n'.join(self.agent_template.capabilities))
        self.system_prompt_input.setPlainText(self.agent_template.system_prompt)
        
        # Convert retry patterns and solutions to JSON strings
        import json
        try:
            retry_patterns_json = json.dumps(self.agent_template.retry_patterns, indent=2)
            self.retry_patterns_input.setPlainText(retry_patterns_json)
        except:
            self.retry_patterns_input.setPlainText('{}')
        
        try:
            retry_solutions_json = json.dumps(self.agent_template.retry_solutions, indent=2)
            self.retry_solutions_input.setPlainText(retry_solutions_json)
        except:
            self.retry_solutions_input.setPlainText('{}')
    
    def get_agent_data(self) -> Dict[str, Any]:
        """Get the agent data from the form"""
        try:
            retry_patterns = json.loads(self.retry_patterns_input.toPlainText() or "{}")
            retry_solutions = json.loads(self.retry_solutions_input.toPlainText() or "{}")
        except json.JSONDecodeError:
            retry_patterns = {}
            retry_solutions = {}
        
        capabilities = [cap.strip() for cap in self.capabilities_input.toPlainText().split('\n') if cap.strip()]
        
        return {
            "name": self.name_input.text().strip(),
            "description": self.description_input.text().strip(),
            "specialization": self.specialization_input.currentText().strip(),
            "capabilities": capabilities,
            "system_prompt": self.system_prompt_input.toPlainText().strip(),
            "retry_patterns": retry_patterns,
            "retry_solutions": retry_solutions
        }
    


class AgentPerformanceWidget(QWidget):
    """Widget for displaying agent performance metrics"""
    
    def __init__(self, agent_creator: AgentCreator, parent=None):
        super().__init__(parent)
        self.agent_creator = agent_creator
        self.init_ui()
        self.refresh_performance_data()
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        # Title
        title = QLabel("Agent Performance Dashboard")
        title.setFont(QFont("Arial", 14, QFont.Weight.Bold))
        layout.addWidget(title)
        
        # Performance table
        self.performance_table = QTableWidget()
        self.performance_table.setColumnCount(7)
        self.performance_table.setHorizontalHeaderLabels([
            "Agent Name", "Specialization", "Usage Count", "Success Rate", 
            "Avg Execution Time", "Performance Score", "Last Used"
        ])
        layout.addWidget(self.performance_table)
        
        # Refresh button
        refresh_btn = QPushButton("Refresh Performance Data")
        refresh_btn.clicked.connect(self.refresh_performance_data)
        layout.addWidget(refresh_btn)
        
        self.setLayout(layout)
    
    def refresh_performance_data(self):
        """Refresh the performance data display"""
        report = self.agent_creator.get_performance_report()
        agent_performance = report.get("agent_performance", {})
        
        self.performance_table.setRowCount(len(agent_performance))
        
        for row, (agent_name, data) in enumerate(agent_performance.items()):
            self.performance_table.setItem(row, 0, QTableWidgetItem(agent_name))
            self.performance_table.setItem(row, 1, QTableWidgetItem(data.get("specialization", "N/A")))
            self.performance_table.setItem(row, 2, QTableWidgetItem(str(data.get("usage_count", 0))))
            self.performance_table.setItem(row, 3, QTableWidgetItem(f"{data.get('success_rate', 0):.2%}"))
            self.performance_table.setItem(row, 4, QTableWidgetItem(f"{data.get('average_execution_time', 0):.2f}s"))
            self.performance_table.setItem(row, 5, QTableWidgetItem(f"{data.get('performance_score', 0):.3f}"))
            self.performance_table.setItem(row, 6, QTableWidgetItem(data.get("last_used", "Never")))
        
        self.performance_table.resizeColumnsToContents()

class AgentCreatorWidget(QWidget):
    """Main widget for agent creation and management"""
    
    agent_created = pyqtSignal(str)  # Signal emitted when agent is created
    agent_selected = pyqtSignal(str)  # Signal emitted when agent is selected
    
    def __init__(self, agent_creator: AgentCreator, parent=None):
        super().__init__(parent)
        self.agent_creator = agent_creator
        self.init_ui()
        self.refresh_agent_list()
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        # Create tab widget
        self.tab_widget = QTabWidget()
        
        # Agent Management Tab
        management_tab = QWidget()
        self.setup_management_tab(management_tab)
        self.tab_widget.addTab(management_tab, "Agent Management")
        
        # Performance Tab
        self.performance_widget = AgentPerformanceWidget(self.agent_creator)
        self.tab_widget.addTab(self.performance_widget, "Performance")
        
        # Recommendations Tab
        recommendations_tab = QWidget()
        self.setup_recommendations_tab(recommendations_tab)
        self.tab_widget.addTab(recommendations_tab, "Recommendations")
        
        layout.addWidget(self.tab_widget)
        self.setLayout(layout)
    
    def setup_management_tab(self, tab_widget):
        """Setup the agent management tab"""
        layout = QVBoxLayout()
        
        # Title
        title = QLabel("Agent Creator & Manager")
        title.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        layout.addWidget(title)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        create_btn = QPushButton("Create New Agent")
        create_btn.clicked.connect(self.create_new_agent)
        button_layout.addWidget(create_btn)
        
        activate_btn = QPushButton("Activate Selected Agent")
        activate_btn.clicked.connect(self.activate_selected_agent)
        button_layout.addWidget(activate_btn)
        
        edit_btn = QPushButton("Edit Agent")
        edit_btn.clicked.connect(self.edit_selected_agent)
        button_layout.addWidget(edit_btn)
        
        export_btn = QPushButton("Export Agent")
        export_btn.clicked.connect(self.export_selected_agent)
        button_layout.addWidget(export_btn)
        
        import_btn = QPushButton("Import Agent")
        import_btn.clicked.connect(self.import_agent)
        button_layout.addWidget(import_btn)
        
        delete_btn = QPushButton("Delete Agent")
        delete_btn.clicked.connect(self.delete_selected_agent)
        button_layout.addWidget(delete_btn)
        
        layout.addLayout(button_layout)
        
        # Agent list
        list_label = QLabel("Available Agents:")
        layout.addWidget(list_label)
        
        self.agent_list = QListWidget()
        layout.addWidget(self.agent_list)
        
        # Agent details
        details_label = QLabel("Agent Details:")
        layout.addWidget(details_label)
        
        self.agent_details = QTextEdit()
        self.agent_details.setReadOnly(True)
        self.agent_details.setMaximumHeight(200)
        layout.addWidget(self.agent_details)
        
        # Connect selection change
        self.agent_list.currentItemChanged.connect(self.show_agent_details)
        
        tab_widget.setLayout(layout)
    
    def setup_recommendations_tab(self, tab_widget):
        """Setup the recommendations tab"""
        layout = QVBoxLayout()
        
        # Title
        title = QLabel("Agent Recommendations")
        title.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        layout.addWidget(title)
        
        # Task input
        task_label = QLabel("Describe your task:")
        layout.addWidget(task_label)
        
        self.task_input = QTextEdit()
        self.task_input.setPlaceholderText("Enter a description of the task you want to accomplish...")
        self.task_input.setMaximumHeight(100)
        layout.addWidget(self.task_input)
        
        # Get recommendation button
        recommend_btn = QPushButton("Get Agent Recommendation")
        recommend_btn.clicked.connect(self.get_task_recommendation)
        layout.addWidget(recommend_btn)
        
        # Results
        results_label = QLabel("Recommendation Results:")
        layout.addWidget(results_label)
        
        self.recommendation_results = QTextEdit()
        self.recommendation_results.setReadOnly(True)
        layout.addWidget(self.recommendation_results)
        
        tab_widget.setLayout(layout)
    
    def refresh_agent_list(self):
        """Refresh the agent list"""
        self.agent_list.clear()
        templates = self.agent_creator.get_agent_templates()
        
        for name, template in templates.items():
            item = QListWidgetItem(f"{name} ({template.specialization})")
            item.setData(Qt.ItemDataRole.UserRole, name)
            self.agent_list.addItem(item)
    
    def show_agent_details(self, current, previous):
        """Show details of the selected agent"""
        if not current:
            self.agent_details.clear()
            return
        
        agent_name = current.data(Qt.ItemDataRole.UserRole)
        templates = self.agent_creator.get_agent_templates()
        
        if agent_name in templates:
            template = templates[agent_name]
            details = f"""Name: {template.name}
Description: {template.description}
Specialization: {template.specialization}
Created: {template.created_at}
Last Used: {template.last_used}
Usage Count: {template.usage_count}
Performance Score: {template.performance_score:.3f}

Capabilities:
{chr(10).join(f"• {cap}" for cap in template.capabilities)}

System Prompt:
{template.system_prompt[:200]}{'...' if len(template.system_prompt) > 200 else ''}"""
            self.agent_details.setPlainText(details)
    
    def create_new_agent(self):
        """Create a new agent template"""
        dialog = AgentCreatorDialog(self)
        
        if dialog.exec() == QDialog.DialogCode.Accepted:
            try:
                data = dialog.get_agent_data()
                
                # Validate required fields
                if not data["name"] or not data["description"] or not data["system_prompt"]:
                    QMessageBox.warning(self, "Invalid Input", "Please fill in all required fields.")
                    return
                
                # Create the agent template
                template = self.agent_creator.create_custom_agent(
                    name=data["name"],
                    description=data["description"],
                    specialization=data["specialization"],
                    capabilities=data["capabilities"],
                    system_prompt=data["system_prompt"],
                    retry_patterns=data["retry_patterns"],
                    retry_solutions=data["retry_solutions"]
                )
                
                self.refresh_agent_list()
                self.agent_created.emit(template.name)
                QMessageBox.information(self, "Success", f"Agent '{template.name}' created successfully!")
                
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to create agent: {str(e)}")
    
    def edit_selected_agent(self):
        """Edit the selected agent template"""
        current_item = self.agent_list.currentItem()
        if not current_item:
            QMessageBox.warning(self, "No Selection", "Please select an agent to edit.")
            return
        
        agent_name = current_item.data(Qt.ItemDataRole.UserRole)
        templates = self.agent_creator.get_agent_templates()
        
        if agent_name not in templates:
            QMessageBox.critical(self, "Error", "Selected agent not found.")
            return
        
        template = templates[agent_name]
        dialog = AgentEditDialog(template, self)
        
        if dialog.exec() == QDialog.DialogCode.Accepted:
            try:
                data = dialog.get_agent_data()
                
                # Validate required fields
                if not data["name"] or not data["description"] or not data["system_prompt"]:
                    QMessageBox.warning(self, "Invalid Input", "Please fill in all required fields.")
                    return
                
                # Check if name changed and if new name already exists
                if data["name"] != dialog.original_name:
                    if data["name"] in templates:
                        QMessageBox.warning(self, "Name Conflict", f"An agent with the name '{data['name']}' already exists.")
                        return
                
                # Update the agent template
                success = self.agent_creator.edit_agent_template(
                    dialog.original_name,
                    name=data["name"],
                    description=data["description"],
                    specialization=data["specialization"],
                    capabilities=data["capabilities"],
                    system_prompt=data["system_prompt"],
                    retry_patterns=data["retry_patterns"],
                    retry_solutions=data["retry_solutions"]
                )
                
                if success:
                    self.refresh_agent_list()
                    QMessageBox.information(self, "Success", f"Agent '{data['name']}' updated successfully!")
                else:
                    QMessageBox.critical(self, "Error", "Failed to update agent template.")
                
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to update agent: {str(e)}")
    
    def activate_selected_agent(self):
        """Activate the selected agent"""
        current_item = self.agent_list.currentItem()
        if not current_item:
            return
        
        agent_name = current_item.data(Qt.ItemDataRole.UserRole)
        self.agent_selected.emit(agent_name)
        QMessageBox.information(self, "Agent Activated", f"Agent '{agent_name}' is now ready for use.")
    
    def export_selected_agent(self):
        """Export the selected agent template"""
        current_item = self.agent_list.currentItem()
        if not current_item:
            return
        
        agent_name = current_item.data(Qt.ItemDataRole.UserRole)
        
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Export Agent Template", f"{agent_name}.json", "JSON Files (*.json)"
        )
        
        if file_path:
            if self.agent_creator.export_agent_template(agent_name, file_path):
                QMessageBox.information(self, "Success", f"Agent '{agent_name}' exported successfully!")
            else:
                QMessageBox.critical(self, "Error", "Failed to export agent template.")
    
    def import_agent(self):
        """Import an agent template"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Import Agent Template", "", "JSON Files (*.json)"
        )
        
        if file_path:
            if self.agent_creator.import_agent_template(file_path):
                self.refresh_agent_list()
                QMessageBox.information(self, "Success", "Agent template imported successfully!")
            else:
                QMessageBox.critical(self, "Error", "Failed to import agent template.")
    
    def delete_selected_agent(self):
        """Delete the selected agent template"""
        current_item = self.agent_list.currentItem()
        if not current_item:
            return
        
        agent_name = current_item.data(Qt.ItemDataRole.UserRole)
        
        reply = QMessageBox.question(
            self, "Confirm Deletion", 
            f"Are you sure you want to delete agent '{agent_name}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            if self.agent_creator.delete_agent_template(agent_name):
                self.refresh_agent_list()
                self.agent_details.clear()
                QMessageBox.information(self, "Success", f"Agent '{agent_name}' deleted successfully!")
            else:
                QMessageBox.critical(self, "Error", "Failed to delete agent template.")
    
    def get_task_recommendation(self):
        """Get agent recommendation for a task"""
        task_description = self.task_input.toPlainText().strip()
        
        if not task_description:
            QMessageBox.warning(self, "Invalid Input", "Please enter a task description.")
            return
        
        # Extract keywords from task description
        keywords = [word.lower().strip() for word in task_description.split() if len(word) > 3]
        
        # Get recommendation
        recommended_agent = self.agent_creator.get_best_agent_for_task(keywords)
        
        if recommended_agent:
            templates = self.agent_creator.get_agent_templates()
            template = templates[recommended_agent]
            
            result = f"""RECOMMENDED AGENT: {recommended_agent}

Specialization: {template.specialization}
Description: {template.description}
Performance Score: {template.performance_score:.3f}
Usage Count: {template.usage_count}

Capabilities:
{chr(10).join(f"• {cap}" for cap in template.capabilities)}

Why this agent was recommended:
• Specializes in {template.specialization}
• Has relevant capabilities for your task
• Performance score: {template.performance_score:.3f}

To use this agent, go to the Agent Management tab and click 'Activate Agent'."""
        else:
            result = "No suitable agent found for this task. Consider creating a custom agent or using the general terminal assistant."
        
        self.recommendation_results.setPlainText(result)
    
    def get_agent_creator(self) -> AgentCreator:
        """Get the agent creator instance"""
        return self.agent_creator