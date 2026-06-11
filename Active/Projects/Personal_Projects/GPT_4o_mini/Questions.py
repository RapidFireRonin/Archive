import sys
import os
import openai
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTextEdit, QComboBox, QMessageBox, QToolTip
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QTextCharFormat, QTextCursor, QColor

# Set up OpenAI API key from environment variable
openai.api_key = os.getenv('OPENAI_API_KEY')
if openai.api_key is None:
    raise ValueError("Please set the OPENAI_API_KEY environment variable")

class DeepQuestionApp(QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()

    def initUI(self):
        # Set window properties
        self.setWindowTitle('Deep Question Explorer')
        self.setGeometry(100, 100, 900, 700)

        # Main layout
        main_layout = QVBoxLayout()

        # Topic input layout
        topic_layout = QHBoxLayout()
        topic_label = QLabel('Topic/Situation:')
        self.topic_input = QLineEdit()
        topic_layout.addWidget(topic_label)
        topic_layout.addWidget(self.topic_input)

        # Settings layout
        settings_layout = QHBoxLayout()
        # Perspective selection
        perspective_label = QLabel('Perspective:')
        self.perspective_combo = QComboBox()
        self.perspective_combo.addItems([
            'Analytical', 'Emotional', 'Ethical', 'Creative',
            'Historical', 'Environmental', 'Technological', 'Cultural',
            'Philosophical', 'Scientific', 'Economic', 'Social',
            'Political', 'Psychological', 'Educational', 'Spiritual'
        ])
        settings_layout.addWidget(perspective_label)
        settings_layout.addWidget(self.perspective_combo)

        # Complexity level
        complexity_label = QLabel('Complexity Level:')
        self.complexity_combo = QComboBox()
        self.complexity_combo.addItems(['Easy', 'Medium', 'Hard', 'Expert'])
        settings_layout.addWidget(complexity_label)
        settings_layout.addWidget(self.complexity_combo)

        # Generate Questions Button
        buttons_layout = QHBoxLayout()
        self.generate_button = QPushButton('Generate Questions')
        self.generate_button.clicked.connect(self.generate_questions)
        self.generate_button.setToolTip('Generate insightful questions based on your topic.')
        buttons_layout.addWidget(self.generate_button)

        # Subtopics Button
        self.subtopics_button = QPushButton('Generate Subtopics')
        self.subtopics_button.clicked.connect(self.generate_subtopics)
        self.subtopics_button.setToolTip('Generate a comprehensive outline of subtopics related to your main topic.')
        buttons_layout.addWidget(self.subtopics_button)

        # Questions display area
        self.questions_display = QTextEdit()
        self.questions_display.setReadOnly(True)

        # Critical Thinking Exercises Buttons
        exercises_layout = QHBoxLayout()
        self.five_whys_button = QPushButton('5 Whys')
        self.five_whys_button.clicked.connect(self.perform_five_whys)
        self.five_whys_button.setToolTip('Apply the 5 Whys technique to analyze the root cause.')

        self.socratic_button = QPushButton('Socratic Dialogue')
        self.socratic_button.clicked.connect(self.perform_socratic_dialogue)
        self.socratic_button.setToolTip('Engage in Socratic questioning to explore underlying beliefs.')

        self.swot_button = QPushButton('SWOT Analysis')
        self.swot_button.clicked.connect(self.perform_swot_analysis)
        self.swot_button.setToolTip('Identify Strengths, Weaknesses, Opportunities, and Threats.')

        self.six_hats_button = QPushButton('Six Thinking Hats')
        self.six_hats_button.clicked.connect(self.perform_six_thinking_hats)
        self.six_hats_button.setToolTip('Approach the topic from six different thinking perspectives.')

        self.debate_button = QPushButton('Debate Preparation')
        self.debate_button.clicked.connect(self.perform_debate_preparation)
        self.debate_button.setToolTip('Prepare arguments for and against the topic.')

        self.reflection_button = QPushButton('Reflection Journal')
        self.reflection_button.clicked.connect(self.perform_reflection_journal)
        self.reflection_button.setToolTip('Reflect on your learning and understanding.')

        self.problem_solving_button = QPushButton('Problem-Solving Activity')
        self.problem_solving_button.clicked.connect(self.perform_problem_solving_activity)
        self.problem_solving_button.setToolTip('Identify problems and propose solutions.')

        self.creative_button = QPushButton('Creative Exercise')
        self.creative_button.clicked.connect(self.perform_creative_exercise)
        self.creative_button.setToolTip('Think about the topic in novel ways.')

        # Additional Techniques
        self.metaphorical_thinking_button = QPushButton('Metaphorical Thinking')
        self.metaphorical_thinking_button.clicked.connect(self.perform_metaphorical_thinking)
        self.metaphorical_thinking_button.setToolTip('Use metaphors to gain new insights.')

        self.brainstorming_button = QPushButton('Brainstorming')
        self.brainstorming_button.clicked.connect(self.perform_brainstorming)
        self.brainstorming_button.setToolTip('Generate a list of ideas without judgment.')

        self.root_cause_button = QPushButton('Root Cause Analysis')
        self.root_cause_button.clicked.connect(self.perform_root_cause_analysis)
        self.root_cause_button.setToolTip('Dig deeper to find the underlying causes.')

        self.mind_mapping_button = QPushButton('Concept Mapping')
        self.mind_mapping_button.clicked.connect(self.perform_concept_mapping)
        self.mind_mapping_button.setToolTip('Create a visual representation of ideas.')

        self.stakeholder_analysis_button = QPushButton('Stakeholder Analysis')
        self.stakeholder_analysis_button.clicked.connect(self.perform_stakeholder_analysis)
        self.stakeholder_analysis_button.setToolTip('Identify and analyze stakeholders involved.')

        # Add buttons to exercises layout
        exercises = [
            self.five_whys_button, self.socratic_button, self.swot_button,
            self.six_hats_button, self.debate_button, self.reflection_button,
            self.problem_solving_button, self.creative_button,
            self.metaphorical_thinking_button, self.brainstorming_button,
            self.root_cause_button, self.mind_mapping_button,
            self.stakeholder_analysis_button
        ]

        for btn in exercises:
            exercises_layout.addWidget(btn)

        # Add widgets to main layout
        main_layout.addLayout(topic_layout)
        main_layout.addLayout(settings_layout)
        main_layout.addLayout(buttons_layout)
        main_layout.addWidget(QLabel('Output:'))
        main_layout.addWidget(self.questions_display)
        main_layout.addLayout(exercises_layout)

        # Set main layout
        self.setLayout(main_layout)

        # Apply styles for a modern look
        self.apply_styles()

    def apply_styles(self):
        # Set global font
        font = QFont('Segoe UI', 10)
        QApplication.instance().setFont(font)

        # Set tool tip style
        QToolTip.setFont(QFont('Segoe UI', 10))

        # Apply stylesheet
        self.setStyleSheet("""
            QWidget {
                background-color: #f0f0f0;
            }
            QLabel {
                font-weight: bold;
                margin: 5px;
            }
            QLineEdit, QTextEdit, QComboBox {
                background-color: #ffffff;
                border: 1px solid #cccccc;
                padding: 6px;
                border-radius: 4px;
            }
            QPushButton {
                background-color: #0078d7;
                color: #ffffff;
                border: none;
                padding: 8px 12px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #005a9e;
            }
            QPushButton:pressed {
                background-color: #003f6b;
            }
            QComboBox::drop-down {
                border-left: 0px;
            }
            QComboBox::down-arrow {
                image: url(None);
            }
            QTextEdit {
                border: 1px solid #cccccc;
                padding: 6px;
                border-radius: 4px;
            }
        """)

    def generate_questions(self):
        topic = self.topic_input.text()
        perspective = self.perspective_combo.currentText()
        complexity = self.complexity_combo.currentText()

        if not topic:
            QMessageBox.warning(self, 'Input Error', 'Please enter a topic or situation.')
            return

        prompt = (
            f"Generate insightful and thought-provoking questions about '{topic}' from a {perspective} perspective, "
            f"with a {complexity.lower()} level of complexity, to help deeply understand the topic."
        )

        try:
            response = openai.chat.completions.create(
                model='gpt-4o',
                messages=[{"role": "user", "content": prompt}],
                max_tokens=1000,
                n=1,
                stop=None,
                temperature=0.7,
            )
            generated_questions = response.choices[0].message.content
            self.display_output("Assistant", generated_questions)
        except Exception as e:
            QMessageBox.critical(self, 'API Error', f"An error occurred: {e}")

    def generate_subtopics(self):
        topic = self.topic_input.text()
        if not topic:
            QMessageBox.warning(self, 'Input Error', 'Please enter a topic or situation.')
            return

        prompt = f"Provide a comprehensive outline of subtopics related to '{topic}' to explore in depth."

        try:
            response = openai.chat.completions.create(
                model='gpt-4o',
                messages=[{"role": "user", "content": prompt}],
                max_tokens=1000,
                n=1,
                stop=None,
                temperature=0.7,
            )
            subtopics = response.choices[0].message.content
            self.display_output("Assistant", subtopics)
        except Exception as e:
            QMessageBox.critical(self, 'API Error', f"An error occurred: {e}")

    def get_selected_text(self):
        # Get the selected text from topic input or questions display
        selected_text = self.questions_display.textCursor().selectedText()
        if not selected_text:
            selected_text = self.topic_input.selectedText()
        if not selected_text:
            selected_text = self.topic_input.text()
        if not selected_text:
            QMessageBox.warning(self, 'Selection Error', 'Please select text or enter a topic to perform the analysis.')
            return None
        return selected_text

    def perform_five_whys(self):
        selected_text = self.get_selected_text()
        if not selected_text:
            return

        prompt = f"Perform the '5 Whys' technique on the following statement:\n\n'{selected_text}'"

        self.perform_analysis(prompt, '5 Whys Result')

    # Implement other critical thinking exercises similarly
    def perform_socratic_dialogue(self):
        selected_text = self.get_selected_text()
        if not selected_text:
            return

        prompt = f"Engage in a Socratic dialogue based on the following statement:\n\n'{selected_text}'"

        self.perform_analysis(prompt, 'Socratic Dialogue Result')

    def perform_swot_analysis(self):
        selected_text = self.get_selected_text()
        if not selected_text:
            return

        prompt = f"Perform a SWOT analysis on the following topic:\n\n'{selected_text}'"

        self.perform_analysis(prompt, 'SWOT Analysis Result')

    def perform_six_thinking_hats(self):
        selected_text = self.get_selected_text()
        if not selected_text:
            return

        prompt = f"Apply the Six Thinking Hats technique to the following topic:\n\n'{selected_text}'"

        self.perform_analysis(prompt, 'Six Thinking Hats Result')

    def perform_debate_preparation(self):
        selected_text = self.get_selected_text()
        if not selected_text:
            return

        prompt = f"Prepare arguments for and against the following statement for a debate:\n\n'{selected_text}'"

        self.perform_analysis(prompt, 'Debate Preparation Result')

    def perform_reflection_journal(self):
        selected_text = self.get_selected_text()
        if not selected_text:
            return

        prompt = f"Write a reflection journal entry based on the following topic:\n\n'{selected_text}'"

        self.perform_analysis(prompt, 'Reflection Journal Result')

    def perform_problem_solving_activity(self):
        selected_text = self.get_selected_text()
        if not selected_text:
            return

        prompt = f"Identify problems related to the following topic and propose possible solutions:\n\n'{selected_text}'"

        self.perform_analysis(prompt, 'Problem-Solving Activity Result')

    def perform_creative_exercise(self):
        selected_text = self.get_selected_text()
        if not selected_text:
            return

        prompt = f"Think about the following topic in a novel or unconventional way and provide creative insights:\n\n'{selected_text}'"

        self.perform_analysis(prompt, 'Creative Exercise Result')

    # Additional techniques
    def perform_metaphorical_thinking(self):
        selected_text = self.get_selected_text()
        if not selected_text:
            return

        prompt = f"Use metaphorical thinking to gain new insights about the following topic:\n\n'{selected_text}'"

        self.perform_analysis(prompt, 'Metaphorical Thinking Result')

    def perform_brainstorming(self):
        selected_text = self.get_selected_text()
        if not selected_text:
            return

        prompt = f"Brainstorm a list of ideas related to the following topic without judgment:\n\n'{selected_text}'"

        self.perform_analysis(prompt, 'Brainstorming Result')

    def perform_root_cause_analysis(self):
        selected_text = self.get_selected_text()
        if not selected_text:
            return

        prompt = f"Perform a root cause analysis on the following issue:\n\n'{selected_text}'"

        self.perform_analysis(prompt, 'Root Cause Analysis Result')

    def perform_concept_mapping(self):
        selected_text = self.get_selected_text()
        if not selected_text:
            return

        prompt = f"Create a conceptual outline mapping the key ideas related to:\n\n'{selected_text}'"

        self.perform_analysis(prompt, 'Concept Mapping Result')

    def perform_stakeholder_analysis(self):
        selected_text = self.get_selected_text()
        if not selected_text:
            return

        prompt = f"Identify and analyze the stakeholders involved in the following topic:\n\n'{selected_text}'"

        self.perform_analysis(prompt, 'Stakeholder Analysis Result')

    def perform_analysis(self, prompt, title):
        try:
            response = openai.chat.completions.create(
                model='gpt-4o',
                messages=[{"role": "user", "content": prompt}],
                max_tokens=1000,
                n=1,
                stop=None,
                temperature=0.7,
            )
            result = response.choices[0].message.content
            self.display_output("Assistant", f"{title}:\n{result}")
        except Exception as e:
            QMessageBox.critical(self, 'API Error', f"An error occurred: {e}")

    def display_output(self, speaker, text):
        # Create a text format for the speaker
        format = QTextCharFormat()
        if speaker == "Assistant":
            format.setForeground(QColor("#0078d7"))
            format.setFontWeight(QFont.Bold)
        else:
            format.setForeground(QColor("#000000"))
            format.setFontWeight(QFont.Normal)

        self.questions_display.setCurrentCharFormat(format)
        self.questions_display.append(f"{speaker}: {text}")
        # Reset format
        self.questions_display.setCurrentCharFormat(QTextCharFormat())

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = DeepQuestionApp()
    window.show()
    sys.exit(app.exec_())
