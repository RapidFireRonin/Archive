import sys
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QLineEdit, QStackedWidget, QComboBox, QProgressBar, QGridLayout, QTextEdit, QScrollArea
from PyQt5.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve
from PyQt5.QtGui import QFont, QIcon

class BiomedicalProductDevelopmentTool(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Biomedical Diagnostic Device Development Tool")
        self.setStyleSheet("""
            QWidget {
                background-color: #FFFFFF;
                color: #2196F3;
                font-family: 'Roboto', sans-serif;
            }
            QPushButton {
                background-color: #2196F3;
                color: #FFFFFF;
                border: none;
                padding: 10px;
                border-radius: 5px;
                font-weight: bold;
                font-size: 16px;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
            QComboBox, QLineEdit, QTextEdit {
                background-color: #E3F2FD;
                color: #2196F3;
                border: 2px solid #2196F3;
                padding: 5px;
                border-radius: 5px;
                font-size: 14px;
            }
            QProgressBar {
                border: 2px solid #2196F3;
                border-radius: 5px;
                text-align: center;
            }
            QProgressBar::chunk {
                background-color: #2196F3;
            }
        """)
        self.setMinimumSize(1000, 700)

        self.development_stages = [
            "Problem Identification",
            "Market Analysis",
            "Concept Generation",
            "Feasibility Study",
            "Design and Development",
            "Prototyping",
            "Testing and Validation",
            "Regulatory Compliance",
            "Manufacturing Planning",
            "Commercialization"
        ]

        self.current_stage = 0
        self.project_data = {}

        self.init_ui()

    def init_ui(self):
        main_layout = QVBoxLayout()

        # Welcome screen
        self.welcome_widget = QWidget()
        welcome_layout = QVBoxLayout()
        welcome_label = QLabel("Welcome to the Biomedical Diagnostic Device Development Tool")
        welcome_label.setAlignment(Qt.AlignCenter)
        welcome_label.setFont(QFont("Roboto", 24, QFont.Bold))
        welcome_label.setStyleSheet("color: #2196F3;")
        welcome_layout.addWidget(welcome_label)

        start_button = QPushButton("Start New Project")
        start_button.clicked.connect(self.start_project)
        welcome_layout.addWidget(start_button)

        self.welcome_widget.setLayout(welcome_layout)

        # Development screen
        self.development_widget = QWidget()
        development_layout = QVBoxLayout()

        # Top bar with current stage and progress
        top_bar = QHBoxLayout()
        self.stage_label = QLabel()
        self.stage_label.setFont(QFont("Roboto", 18, QFont.Bold))
        top_bar.addWidget(self.stage_label)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, len(self.development_stages))
        top_bar.addWidget(self.progress_bar)
        development_layout.addLayout(top_bar)

        # Scrollable content area
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        content_widget = QWidget()
        self.content_layout = QVBoxLayout(content_widget)
        scroll_area.setWidget(content_widget)
        development_layout.addWidget(scroll_area)

        # Navigation buttons
        nav_layout = QHBoxLayout()
        self.prev_button = QPushButton("Previous Stage")
        self.prev_button.clicked.connect(self.prev_stage)
        nav_layout.addWidget(self.prev_button)
        self.next_button = QPushButton("Next Stage")
        self.next_button.clicked.connect(self.next_stage)
        nav_layout.addWidget(self.next_button)
        development_layout.addLayout(nav_layout)

        self.development_widget.setLayout(development_layout)

        # Stacked widget to manage screens
        self.stacked_widget = QStackedWidget()
        self.stacked_widget.addWidget(self.welcome_widget)
        self.stacked_widget.addWidget(self.development_widget)

        main_layout.addWidget(self.stacked_widget)
        self.setLayout(main_layout)

    def start_project(self):
        self.current_stage = 0
        self.project_data = {}
        self.update_development_screen()
        self.stacked_widget.setCurrentIndex(1)  # Switch to development screen

    def update_development_screen(self):
        self.stage_label.setText(f"Stage {self.current_stage + 1}: {self.development_stages[self.current_stage]}")
        self.progress_bar.setValue(self.current_stage)

        # Clear previous content
        for i in reversed(range(self.content_layout.count())): 
            self.content_layout.itemAt(i).widget().setParent(None)

        # Add new content based on the current stage
        if self.current_stage == 0:  # Problem Identification
            self.content_layout.addWidget(QLabel("Describe the medical problem you're addressing:"))
            problem_description = QTextEdit()
            problem_description.setPlaceholderText("E.g., Early detection of sepsis in ICU patients")
            self.content_layout.addWidget(problem_description)

            self.content_layout.addWidget(QLabel("What are the current limitations in diagnosing this problem?"))
            limitations = QTextEdit()
            limitations.setPlaceholderText("E.g., Slow turnaround time of current tests, low specificity")
            self.content_layout.addWidget(limitations)

        elif self.current_stage == 1:  # Market Analysis
            self.content_layout.addWidget(QLabel("Estimate the market size for your diagnostic device:"))
            market_size = QLineEdit()
            market_size.setPlaceholderText("E.g., $500 million annually")
            self.content_layout.addWidget(market_size)

            self.content_layout.addWidget(QLabel("Who are your main competitors?"))
            competitors = QTextEdit()
            competitors.setPlaceholderText("List major companies and their products")
            self.content_layout.addWidget(competitors)

        elif self.current_stage == 2:  # Concept Generation
            self.content_layout.addWidget(QLabel("Describe your proposed diagnostic solution:"))
            solution_description = QTextEdit()
            solution_description.setPlaceholderText("E.g., A point-of-care device that measures biomarker X")
            self.content_layout.addWidget(solution_description)

            self.content_layout.addWidget(QLabel("What is the key innovation in your approach?"))
            innovation = QLineEdit()
            innovation.setPlaceholderText("E.g., Novel microfluidic chip design")
            self.content_layout.addWidget(innovation)

        # Add more elif blocks for other stages...

        elif self.current_stage == 9:  # Commercialization
            self.content_layout.addWidget(QLabel("Outline your go-to-market strategy:"))
            strategy = QTextEdit()
            strategy.setPlaceholderText("E.g., Partner with major hospital chains for initial adoption")
            self.content_layout.addWidget(strategy)

            self.content_layout.addWidget(QLabel("What is your projected timeline for market entry?"))
            timeline = QLineEdit()
            timeline.setPlaceholderText("E.g., Q4 2024")
            self.content_layout.addWidget(timeline)

        # Update button states
        self.prev_button.setEnabled(self.current_stage > 0)
        self.next_button.setText("Next Stage" if self.current_stage < len(self.development_stages) - 1 else "Finish")

    def next_stage(self):
        if self.current_stage < len(self.development_stages) - 1:
            self.current_stage += 1
            self.update_development_screen()
        else:
            self.finish_project()

    def prev_stage(self):
        if self.current_stage > 0:
            self.current_stage -= 1
            self.update_development_screen()

    def finish_project(self):
        # Here you would typically save the project data and generate a report
        print("Project completed!")
        self.stacked_widget.setCurrentIndex(0)  # Return to welcome screen

if __name__ == "__main__":
    app = QApplication(sys.argv)
    tool = BiomedicalProductDevelopmentTool()
    tool.show()
    sys.exit(app.exec_())
