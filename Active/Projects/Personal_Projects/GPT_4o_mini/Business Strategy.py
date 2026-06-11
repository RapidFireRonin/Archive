import sys
import os
from PyQt5.QtWidgets import (QApplication, QMainWindow, QTextEdit, QLineEdit, QPushButton, 
                             QVBoxLayout, QHBoxLayout, QWidget, QComboBox, QLabel, QStackedWidget, 
                             QScrollArea, QGroupBox, QFrame, QFileDialog)
from PyQt5.QtGui import QFont, QPalette, QColor
from PyQt5.QtCore import Qt, pyqtSignal
import openai
import json
import sys
import os
from PyQt5.QtWidgets import (QApplication, QMainWindow, QTextEdit, QLineEdit, QPushButton, 
                             QVBoxLayout, QHBoxLayout, QWidget, QComboBox, QLabel, QStackedWidget, 
                             QScrollArea, QGroupBox, QFrame, QSplitter, QListWidget, QListWidgetItem)
from PyQt5.QtGui import QFont, QPalette, QColor, QIcon
from PyQt5.QtCore import Qt, pyqtSignal, QSize
import openai

class ClickableLineEdit(QFrame):
    clicked = pyqtSignal()

    def __init__(self, placeholder="Click to edit", parent=None):
        super().__init__(parent)
        self.layout = QHBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.text = QLabel(placeholder)
        self.text.setStyleSheet("color: gray;")
        self.layout.addWidget(self.text)
        self.line = QFrame()
        self.line.setFrameShape(QFrame.HLine)
        self.line.setFrameShadow(QFrame.Sunken)
        self.layout.addWidget(self.line)
        self.setFixedHeight(30)
        self.edit = QLineEdit(self)
        self.edit.setFrame(False)
        self.edit.hide()
        self.edit.editingFinished.connect(self.editingFinished)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.switchToEdit()

    def switchToEdit(self):
        self.text.hide()
        self.line.hide()
        self.edit.show()
        self.edit.setFocus()
        self.edit.setText(self.text.text() if self.text.text() != "Click to edit" else "")

    def editingFinished(self):
        text = self.edit.text()
        if text:
            self.text.setText(text)
            self.text.setStyleSheet("color: black;")
        else:
            self.text.setText("Click to edit")
            self.text.setStyleSheet("color: gray;")
        self.edit.hide()
        self.text.show()
        self.line.show()

    def getText(self):
        return self.text.text() if self.text.text() != "Click to edit" else ""

    def setText(self, text):
        self.text.setText(text)
        if text:
            self.text.setStyleSheet("color: black;")
        else:
            self.text.setStyleSheet("color: gray;")
    
class BusinessProfileCreator:
    def __init__(self):
        self.template = [
    ("1. Executive Summary", [
        "Company name: ________",
        "Mission statement: ________",
        "Vision: ________",
        "Core values: ________",
        "Business concept: ________",
        "Target market: ________",
        "Unique value proposition: ________",
        "Key financials (revenue, profit projections): ________",
        "Current stage of business: ________",
        "Notable achievements to date: ________"
    ]),
    ("2. Problem and Solution Analysis", [
        "Primary problem addressed: ________",
        "Scope and impact of the problem: ________",
        "Existing solutions and their limitations: ________",
        "Our innovative solution: ________",
        "Key features and benefits: ________",
        "How our solution overcomes existing limitations: ________",
        "Potential future applications or expansions: ________"
    ]),
    ("3. Market Analysis", [
        "Total addressable market (TAM): $________",
        "Serviceable available market (SAM): $________",
        "Serviceable obtainable market (SOM): $________",
        "Market growth rate and projections: ________",
        "Key market trends and drivers: ________",
        "Regulatory environment and potential changes: ________",
        "Seasonal factors or cyclical patterns: ________"
    ]),
    ("4. Customer Analysis", [
        "Primary customer segments: ________",
        "Customer demographics and psychographics: ________",
        "Customer pain points and needs: ________",
        "Customer buying behavior and decision process: ________",
        "Customer lifetime value (CLV): $________",
        "Early adopters profile: ________",
        "Customer feedback and validation: ________"
    ]),
    ("5. Competitive Landscape", [
        "Direct competitors: ________",
        "Indirect competitors: ________",
        "Competitive analysis (strengths and weaknesses): ________",
        "Market positioning map: ________",
        "Barriers to entry: ________",
        "Our sustainable competitive advantages: ________",
        "Potential future competitors: ________"
    ]),
    ("6. Product/Service Offering", [
        "Detailed product/service description: ________",
        "Core features and functionalities: ________",
        "Technology stack or key methodologies: ________",
        "Product roadmap and future enhancements: ________",
        "Intellectual property strategy: ________",
        "Product/service architecture: ________",
        "Third-party integrations or partnerships: ________"
    ]),
    ("7. Business Model", [
        "Revenue streams: ________",
        "Pricing strategy and models: ________",
        "Cost structure (fixed vs. variable costs): ________",
        "Profitability analysis: ________",
        "Scalability of the business model: ________",
        "Key resources and activities: ________",
        "Strategic partnerships: ________"
    ]),
    ("8. Go-to-Market Strategy", [
        "Market entry strategy: ________",
        "Marketing channels and tactics: ________",
        "Content strategy: ________",
        "Customer acquisition strategy: ________",
        "Sales process and pipeline: ________",
        "Customer onboarding process: ________",
        "Retention and loyalty programs: ________",
        "Growth hacking techniques: ________"
    ]),
    ("9. Operations and Logistics", [
        "Operational workflow: ________",
        "Supply chain management: ________",
        "Quality control processes: ________",
        "Inventory management (if applicable): ________",
        "Facilities and equipment needs: ________",
        "Capacity planning: ________",
        "Operational risks and mitigation strategies: ________"
    ]),
    ("10. Technology and Innovation", [
        "Core technologies used: ________",
        "Proprietary technologies developed: ________",
        "R&D strategy: ________",
        "Innovation process: ________",
        "Technology partners or vendors: ________",
        "Data management and security: ________",
        "Emerging technologies impact assessment: ________"
    ]),
    ("11. Team and Organization", [
        "Founding team and key personnel: ________",
        "Organizational structure: ________",
        "Advisory board: ________",
        "Key hires and timeline: ________",
        "Skills gap analysis: ________",
        "Company culture and values: ________",
        "Employee value proposition: ________",
        "Training and development programs: ________"
    ]),
    ("12. Financial Projections", [
        "Startup costs and capital expenditures: ________",
        "Monthly burn rate: ________",
        "Revenue projections (5 years): ________",
        "Expense projections (5 years): ________",
        "Profitability analysis and timeline: ________",
        "Cash flow projections: ________",
        "Break-even analysis: ________",
        "Key financial ratios: ________"
    ]),
    ("13. Funding Strategy", [
        "Total funding required: ________",
        "Funding stages and milestones: ________",
        "Sources of funding (equity, debt, grants): ________",
        "Use of funds: ________",
        "Investor value proposition: ________",
        "Exit strategy options: ________",
        "Valuation methodology: ________"
    ]),
    ("14. Risk Assessment and Mitigation", [
        "Market risks: ________",
        "Technological risks: ________",
        "Operational risks: ________",
        "Financial risks: ________",
        "Legal and regulatory risks: ________",
        "Mitigation strategies for each risk: ________",
        "Contingency plans: ________",
        "Insurance needs: ________"
    ]),
    ("15. Legal and Compliance", [
        "Business structure and rationale: ________",
        "Regulatory requirements: ________",
        "Necessary permits and licenses: ________",
        "Intellectual property protection strategy: ________",
        "Key contracts and agreements: ________",
        "Privacy and data protection measures: ________",
        "Potential legal challenges: ________"
    ]),
    ("16. Social Responsibility and Sustainability", [
        "Environmental impact and sustainability initiatives: ________",
        "Social impact goals: ________",
        "Ethical business practices: ________",
        "Diversity and inclusion strategy: ________",
        "Community engagement plans: ________",
        "Sustainability reporting approach: ________",
        "Alignment with UN Sustainable Development Goals: ________"
    ]),
    ("17. Metrics and Milestones", [
        "Key performance indicators (KPIs): ________",
        "OKRs (Objectives and Key Results): ________",
        "6-month milestones: ________",
        "1-year goals: ________",
        "3-year targets: ________",
        "5-year vision: ________",
        "Methodology for tracking and reporting progress: ________"
    ])
        ]
        self.responses = {}

    def get_all_questions(self):
        return self.template

    def set_response(self, tag, sub_index, response):
        if tag not in self.responses:
            self.responses[tag] = {}
        self.responses[tag][sub_index] = response

    def get_business_profile(self):
        profile = "Business Profile:\n\n"
        for tag, questions in self.template:
            profile += f"{tag}:\n"
            for i, question in enumerate(questions):
                response = self.responses.get(tag, {}).get(i, 'Not provided')
                profile += f"  - {question.split('________')[0]}{response}\n"
            profile += "\n"
        return profile
    
    def save_profile(self, filename):
        with open(filename, 'w') as file:
            json.dump(self.responses, file)

    def load_profile(self, filename):
        with open(filename, 'r') as file:
            self.responses = json.load(file)

class BusinessStrategyChatbot:
    def __init__(self):
        self.openai = openai
        self.openai.api_key = os.getenv('OPENAI_API_KEY')
        self.strategy_areas = [
            "Vision and Mission Statements", "Core Values", "SWOT Analysis", "Market Analysis",
            "Target Audience", "Competitive Analysis", "Unique Value Proposition", "Goals and Objectives",
            "Strategic Initiatives", "Business Model", "Revenue Streams", "Cost Structure",
            "Operational Plan", "Marketing and Sales Strategy", "Product or Service Offering",
            "Pricing Strategy", "Distribution Channels", "Technology and Innovation",
            "Human Resources", "Financial Plan", "Risk Management", "Corporate Social Responsibility",
            "Legal and Regulatory Compliance", "Performance Metrics and KPIs", "Change Management",
            "Stakeholder Engagement", "Continuous Improvement", "Exit Strategy"
        ]

    def generate_response(self, user_input, strategy_area, business_profile):
        system_message = self.get_system_message(strategy_area, business_profile)
        try:
            response = self.openai.ChatCompletion.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": system_message},
                    {"role": "user", "content": user_input}
                ]
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"An error occurred: {str(e)}"

    def get_system_message(self, strategy_area, business_profile):
        base_message = f"You are a professional business strategy assistant specializing in {strategy_area}. "
        base_message += "Use the following business profile to inform your responses:\n\n"
        base_message += business_profile
        return base_message

class ChatbotGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.chatbot = BusinessStrategyChatbot()
        self.profile_creator = BusinessProfileCreator()
        self.init_ui()
        self.business_profile = ""
        self.profile_directory = "profiles"

        # Ensure profile directory exists
        if not os.path.exists(self.profile_directory):
            os.makedirs(self.profile_directory)

    def init_ui(self):
        self.setWindowTitle('Business Strategy Chatbot')
        self.setGeometry(100, 100, 1400, 900)
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f0f4f8;
            }
            QLabel {
                font-size: 14px;
            }
            QLineEdit, QTextEdit, QComboBox {
                font-size: 14px;
                padding: 8px;
                border: 1px solid #ccc;
                border-radius: 4px;
            }
            QPushButton {
                font-size: 14px;
                padding: 10px 20px;
                border-radius: 4px;
                color: white;
                background-color: #4a90e2;
            }
            QPushButton:hover {
                background-color: #357ae8;
            }
            QGroupBox {
                font-size: 16px;
                font-weight: bold;
                border: 2px solid #4a90e2;
                border-radius: 6px;
                margin-top: 12px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
        """)

        central_widget = QWidget()
        main_layout = QVBoxLayout(central_widget)

        # Create a tab-like widget for switching between profile creation and chat
        self.tab_widget = QListWidget()
        self.tab_widget.setFixedWidth(200)
        self.tab_widget.addItem("Business Profile")
        self.tab_widget.addItem("Strategy Chat")
        self.tab_widget.addItem("Saved Profiles")
        self.tab_widget.setCurrentRow(0)
        self.tab_widget.currentRowChanged.connect(self.switch_page)
        self.tab_widget.setStyleSheet("""
            QListWidget {
                font-size: 16px;
                border: none;
                background-color: #e6e9ed;
            }
            QListWidget::item {
                height: 50px;
                padding-left: 10px;
            }
            QListWidget::item:selected {
                background-color: #4a90e2;
                color: white;
            }
        """)

        # Create a stacked widget to hold the pages
        self.stacked_widget = QStackedWidget()
        self.stacked_widget.addWidget(self.create_profile_page())
        self.stacked_widget.addWidget(self.create_chat_page())
        self.stacked_widget.addWidget(self.create_saved_profiles_page())

        # Create a splitter to allow resizing
        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(self.tab_widget)
        splitter.addWidget(self.stacked_widget)
        splitter.setStretchFactor(1, 1)

        main_layout.addWidget(splitter)
        self.setCentralWidget(central_widget)

    def create_profile_page(self):
        profile_page = QScrollArea()
        profile_widget = QWidget()
        profile_layout = QVBoxLayout()

        self.profile_inputs = {}

        for tag, questions in self.profile_creator.get_all_questions():
            group_box = QGroupBox(tag)
            group_layout = QVBoxLayout()
            for i, question in enumerate(questions):
                question_parts = question.split("________")
                question_layout = QHBoxLayout()
                question_layout.addWidget(QLabel(question_parts[0]))
                clickable_edit = ClickableLineEdit()
                question_layout.addWidget(clickable_edit)
                if len(question_parts) > 1:
                    question_layout.addWidget(QLabel(question_parts[1]))
                group_layout.addLayout(question_layout)
                self.profile_inputs[(tag, i)] = clickable_edit
            group_box.setLayout(group_layout)
            profile_layout.addWidget(group_box)

        save_button = QPushButton('Save Business Profile')
        save_button.clicked.connect(self.save_business_profile)
        profile_layout.addWidget(save_button)

        profile_widget.setLayout(profile_layout)
        profile_page.setWidget(profile_widget)
        profile_page.setWidgetResizable(True)
        return profile_page

    def create_chat_page(self):
        chat_page = QWidget()
        chat_layout = QVBoxLayout()

        self.strategy_area_selector = QComboBox()
        self.strategy_area_selector.addItems(self.chatbot.strategy_areas)
        chat_layout.addWidget(self.strategy_area_selector)

        self.chat_history = QTextEdit()
        self.chat_history.setReadOnly(True)
        chat_layout.addWidget(self.chat_history)

        input_layout = QHBoxLayout()
        self.input_field = QLineEdit()
        self.input_field.setPlaceholderText("Type your message here...")
        input_layout.addWidget(self.input_field)

        self.send_button = QPushButton('Send')
        self.send_button.setIcon(QIcon('path_to_send_icon.png'))  # Add an icon (replace with actual path)
        self.send_button.clicked.connect(self.on_send)
        input_layout.addWidget(self.send_button)

        chat_layout.addLayout(input_layout)
        chat_page.setLayout(chat_layout)
        return chat_page

    def create_saved_profiles_page(self):
        saved_profiles_page = QWidget()
        layout = QVBoxLayout()

        self.profiles_list = QListWidget()
        self.profiles_list.setIconSize(QSize(64, 64))
        self.profiles_list.itemClicked.connect(self.load_selected_profile)
        layout.addWidget(self.profiles_list)

        button_layout = QHBoxLayout()
        load_button = QPushButton('Load Profile')
        load_button.clicked.connect(self.load_profile_from_file)
        save_button = QPushButton('Save Profile')
        save_button.clicked.connect(self.save_profile_to_file)
        delete_button = QPushButton('Delete Profile')
        delete_button.clicked.connect(self.delete_selected_profile)

        button_layout.addWidget(load_button)
        button_layout.addWidget(save_button)
        button_layout.addWidget(delete_button)
        layout.addLayout(button_layout)

        saved_profiles_page.setLayout(layout)
        return saved_profiles_page

    def switch_page(self, index):
        self.stacked_widget.setCurrentIndex(index)
        if index == 2:  # Saved Profiles tab
            self.update_profiles_list()

    def save_business_profile(self):
        for (tag, sub_index), clickable_edit in self.profile_inputs.items():
            self.profile_creator.set_response(tag, sub_index, clickable_edit.getText())
        self.business_profile = self.profile_creator.get_business_profile()
        self.chat_history.setText(self.business_profile)
        self.tab_widget.setCurrentRow(1)  # Switch to strategy chat page

    def on_send(self):
        user_input = self.input_field.text()
        selected_area = self.strategy_area_selector.currentText()
        self.chat_history.append(f"<b>You:</b> {user_input}")
        
        response = self.chatbot.generate_response(user_input, selected_area, self.business_profile)
        self.chat_history.append(f"<b>Chatbot ({selected_area}):</b> {response}")
        
        self.input_field.clear()

    def save_profile_to_file(self):
        filename, _ = QFileDialog.getSaveFileName(self, "Save Profile", "", "JSON Files (*.json)")
        if filename:
            self.profile_creator.save_profile(filename)
            self.update_profiles_list()

    def load_profile_from_file(self):
        filename, _ = QFileDialog.getOpenFileName(self, "Load Profile", "", "JSON Files (*.json)")
        if filename:
            self.profile_creator.load_profile(filename)
            self.update_profile_inputs()

    def update_profile_inputs(self):
        for (tag, sub_index), clickable_edit in self.profile_inputs.items():
            response = self.profile_creator.responses.get(tag, {}).get(sub_index, "Click to edit")
            clickable_edit.setText(response if response != "Not provided" else "Click to edit")

    def update_profiles_list(self):
        self.profiles_list.clear()
        profile_files = [f for f in os.listdir(self.profile_directory) if f.endswith(".json")]
        for profile in profile_files:
            item = QListWidgetItem(QIcon("path_to_icon.png"), profile)  # Replace with actual icon path
            self.profiles_list.addItem(item)

    def load_selected_profile(self, item):
        profile_path = os.path.join(self.profile_directory, item.text())
        if profile_path:
            self.profile_creator.load_profile(profile_path)
            self.update_profile_inputs()

    def delete_selected_profile(self):
        selected_item = self.profiles_list.currentItem()
        if selected_item:
            profile_path = os.path.join(self.profile_directory, selected_item.text())
            if profile_path and os.path.exists(profile_path):
                os.remove(profile_path)
                self.profiles_list.takeItem(self.profiles_list.row(selected_item))

def main():
    app = QApplication(sys.argv)
    gui = ChatbotGUI()
    gui.show()
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()