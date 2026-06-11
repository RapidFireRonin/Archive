import sys
import os
import json
from PyQt6.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QWidget, QLabel, QTextEdit, QPushButton
from PyQt6.QtWebEngineWidgets import QWebEngineView
from pydantic import BaseModel
from typing import List
import plotly.graph_objects as go
from openai import OpenAI

# Retrieve API key from environment variables
api_key = os.getenv('OPENAI_API_KEY')
client = OpenAI(api_key=api_key)

# Define the BusinessCaseStudy Pydantic model
class BusinessCaseStudy(BaseModel):
    executive_summary: str
    problem_statement: str
    market_analysis: str
    solution_overview: str
    competitive_analysis: str
    financial_projections: str
    risk_assessment: str
    conclusion: str

class CustomCaseStudyTab(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout()

        self.input_label = QLabel("Enter Case Study Topic:")
        self.input_text = QTextEdit()
        self.generate_button = QPushButton("Generate Case Study")

        # Create separate QTextEdit widgets for the case study sections
        self.output_executive_summary = QTextEdit()
        self.output_executive_summary.setReadOnly(True)
        self.output_problem_statement = QTextEdit()
        self.output_problem_statement.setReadOnly(True)
        self.output_market_analysis = QTextEdit()
        self.output_market_analysis.setReadOnly(True)
        self.output_solution_overview = QTextEdit()
        self.output_solution_overview.setReadOnly(True)
        self.output_competitive_analysis = QTextEdit()
        self.output_competitive_analysis.setReadOnly(True)
        self.output_financial_projections = QTextEdit()
        self.output_financial_projections.setReadOnly(True)
        self.output_risk_assessment = QTextEdit()
        self.output_risk_assessment.setReadOnly(True)
        self.output_conclusion = QTextEdit()
        self.output_conclusion.setReadOnly(True)

        # WebEngineView for displaying interactive charts
        self.chart_view = QWebEngineView()

        # Apply the specific styles
        self.setStyleSheet("""
            QWidget {
                font-size: 14px;
                background-color: #ffffff;
            }
            QLineEdit, QTextEdit {
                border: 1px solid #ccc;
                border-radius: 4px;
                padding: 8px;
                font-size: 14px;
                background-color: #f0f0f0;
                color: #333333;
            }
            QPushButton {
                background-color: #007bff;
                color: white;
                padding: 10px;
                border-radius: 4px;
                border: none;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #0056b3;
            }
            QLabel {
                color: #333333;
            }
        """)

        self.generate_button.clicked.connect(self.generate_case_study)

        layout.addWidget(self.input_label)
        layout.addWidget(self.input_text)
        layout.addWidget(self.generate_button)
        layout.addWidget(QLabel("<b>Executive Summary:</b>"))
        layout.addWidget(self.output_executive_summary)
        layout.addWidget(QLabel("<b>Problem Statement:</b>"))
        layout.addWidget(self.output_problem_statement)
        layout.addWidget(QLabel("<b>Market Analysis:</b>"))
        layout.addWidget(self.output_market_analysis)
        layout.addWidget(QLabel("<b>Solution Overview:</b>"))
        layout.addWidget(self.output_solution_overview)
        layout.addWidget(QLabel("<b>Competitive Analysis:</b>"))
        layout.addWidget(self.output_competitive_analysis)
        layout.addWidget(QLabel("<b>Financial Projections:</b>"))
        layout.addWidget(self.output_financial_projections)
        layout.addWidget(QLabel("<b>Risk Assessment:</b>"))
        layout.addWidget(self.output_risk_assessment)
        layout.addWidget(QLabel("<b>Conclusion:</b>"))
        layout.addWidget(self.output_conclusion)
        layout.addWidget(self.chart_view)  # Add chart view to the layout

        self.setLayout(layout)

    def generate_case_study(self):
        topic = self.input_text.toPlainText()

        try:
            # Define a prompt that instructs the model to generate a business case study
            system_prompt = (
                "You are an AI assistant that generates comprehensive business case studies. "
                "Create detailed sections including an Executive Summary, Problem Statement, Market Analysis, "
                "Solution Overview, Competitive Analysis, Financial Projections, Risk Assessment, and Conclusion for the following topic:\n\n"
                f"{topic}"
            )

            # Use the model to generate the structured business case study
            completion = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": topic}
                ]
            )

            # Since the API response is a plain string, process it accordingly
            result = completion.choices[0].message.content

            # Clear previous output
            self.output_executive_summary.clear()
            self.output_problem_statement.clear()
            self.output_market_analysis.clear()
            self.output_solution_overview.clear()
            self.output_competitive_analysis.clear()
            self.output_financial_projections.clear()
            self.output_risk_assessment.clear()
            self.output_conclusion.clear()

            # Split the result by the section headers and populate the respective fields
            if result:
                sections = result.split("\n\n")
                section_map = {
                    "Executive Summary": self.output_executive_summary,
                    "Problem Statement": self.output_problem_statement,
                    "Market Analysis": self.output_market_analysis,
                    "Solution Overview": self.output_solution_overview,
                    "Competitive Analysis": self.output_competitive_analysis,
                    "Financial Projections": self.output_financial_projections,
                    "Risk Assessment": self.output_risk_assessment,
                    "Conclusion": self.output_conclusion,
                }

                for section in sections:
                    header, *content = section.split("\n", 1)
                    content = content[0] if content else ""
                    if header in section_map:
                        section_map[header].setText(content.strip())

            else:
                self.output_executive_summary.setText("The response was not in the expected format.")

        except Exception as e:
            self.output_executive_summary.setText(f"Error: {str(e)}")
            print(f"Error: {str(e)}")


    def generate_financial_chart(self):
        # Generate a sample financial projection chart using Plotly
        fig = go.Figure(data=[go.Bar(x=['Q1', 'Q2', 'Q3', 'Q4'], y=[20000, 30000, 40000, 50000])])
        fig.update_layout(title='Financial Projections')
        chart_html = fig.to_html(include_plotlyjs='cdn')

        # Set the generated HTML into the QWebEngineView
        self.chart_view.setHtml(chart_html)

def main():
    app = QApplication(sys.argv)
    main_window = QMainWindow()
    main_window.setWindowTitle("Business Case Study Generator")
    main_window.setGeometry(100, 100, 1200, 800)

    tab = CustomCaseStudyTab()
    main_window.setCentralWidget(tab)

    # Apply the specified style to the main window
    main_window.setStyleSheet("""
        QWidget {
            font-size: 14px;
            background-color: #ffffff;
        }
        QTabWidget::pane {
            border: 1px solid #cccccc;
            background: white;
        }
        QTabWidget::tab-bar {
            left: 5px;
        }
        QTabBar::tab {
            background: #f0f0f0;
            border: 1px solid #cccccc;
            padding: 5px;
            min-width: 50px;
            margin-right: 2px;
        }
        QTabBar::tab:selected {
            background: #ffffff;
            border-bottom-color: #ffffff;
        }
        QComboBox {
            background-color: #f0f0f0;
            color: #333333;
            border: 1px solid #ccc;
            border-radius: 4px;
            padding: 5px;
        }
        QComboBox QAbstractItemView {
            background-color: #ffffff;
            color: #333333;
            selection-background-color: #007bff;
            selection-color: white;
            border: 1px solid #ccc;
        }
        QLineEdit, QTextEdit {
            border: 1px solid #ccc;
            border-radius: 4px;
            padding: 8px;
            font-size: 14px;
            background-color: #f0f0f0;
            color: #333333;
        }
        QPushButton {
            background-color: #007bff;
            color: white;
            padding: 10px;
            border-radius: 4px;
            border: none;
            font-size: 14px;
        }
        QPushButton:hover {
            background-color: #0056b3;
        }
        QLabel {
            color: #333333;
        }
    """)

    main_window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
