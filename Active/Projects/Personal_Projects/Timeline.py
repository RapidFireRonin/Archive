import sys
import os
import pandas as pd
import plotly.express as px
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton, QFileDialog, QMessageBox
from anthropic import Client

# Load your Anthropic API key from environment variables
anthropic_api_key = os.getenv('ANTHROPIC_API_KEY')
client = Client(api_key=anthropic_api_key)

class TimelineGraphApp(QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()

    def initUI(self):
        self.setWindowTitle('Timeline Graph App with Plotly and AI')
        self.setGeometry(100, 100, 400, 400)

        layout = QVBoxLayout()

        self.xy_label = QLabel('Enter series name, date, value, and optional label pairs (e.g., "Series1 2023-01-01,100,A 2023-02-01,200,B"):', self)
        layout.addWidget(self.xy_label)

        self.xy_input = QLineEdit(self)
        layout.addWidget(self.xy_input)

        self.plot_button = QPushButton('Generate Timeline Graph', self)
        self.plot_button.clicked.connect(self.plot_timeline)
        layout.addWidget(self.plot_button)

        self.gpt_label = QLabel('Describe what you want to graph:', self)
        layout.addWidget(self.gpt_label)

        self.gpt_input = QLineEdit(self)
        layout.addWidget(self.gpt_input)

        self.gpt_button = QPushButton('Get Data from GPT', self)
        self.gpt_button.clicked.connect(self.query_gpt)
        layout.addWidget(self.gpt_button)

        self.import_button = QPushButton('Import Data from CSV', self)
        self.import_button.clicked.connect(self.import_csv)
        layout.addWidget(self.import_button)

        self.setLayout(layout)

    def plot_timeline(self):
        try:
            data = self.parse_input(self.xy_input.text())
            if data.empty:
                raise ValueError("No valid data to plot.")

            fig = px.line(data, x='date', y='value', color='series', text='label',
                          title='Timeline Graph with Plotly')
            fig.update_traces(textposition='top center')
            fig.show()
        except ValueError as e:
            QMessageBox.critical(self, 'Input Error', str(e))
        except Exception as e:
            QMessageBox.critical(self, 'Error', f"An unexpected error occurred: {str(e)}")

    def query_gpt(self):
        prompt = self.gpt_input.text()
        if not prompt:
            QMessageBox.warning(self, 'Input Warning', 'Please enter a description for the graph.')
            return

        try:
            # Call the Anthropic API
            response = client.messages.create(
                model="claude-3-haiku-20240307",
                max_tokens=1000,
                temperature=0.0,
                system="You are a graphing calculator. Based on the input only, generate date and value pairs for a timeline graph. Use this format: 'SeriesName date,value,label date,value,label ...'. Do not include any explanation or other text.",
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            # Extract and set the chatbot's response to the input field
            if response and response.content:
                gpt_output = " ".join(block.text for block in response.content)
                print(f"GPT Output: {gpt_output}")  # Debug print to see the raw output
                self.xy_input.setText(gpt_output)
            else:
                QMessageBox.critical(self, 'Error', 'Error in response from GPT.')
        except Exception as e:
            QMessageBox.critical(self, 'Error', f"An error occurred while querying GPT: {str(e)}")

    def import_csv(self):
        options = QFileDialog.Options()
        fileName, _ = QFileDialog.getOpenFileName(self, "Import CSV", "", "CSV Files (*.csv);;All Files (*)", options=options)
        if fileName:
            try:
                df = pd.read_csv(fileName)
                if 'series' in df.columns and 'date' in df.columns and 'value' in df.columns:
                    if 'label' not in df.columns:
                        df['label'] = ''
                    self.xy_input.setText(self.format_df_to_input(df))
                else:
                    QMessageBox.critical(self, 'Error', 'CSV must contain series, date, and value columns.')
            except Exception as e:
                QMessageBox.critical(self, 'Error', f"An error occurred while importing CSV: {str(e)}")

    def parse_input(self, input_text):
        data = []
        series_name = None

        for token in input_text.split():
            if ',' in token:
                parts = token.split(',')
                if len(parts) == 2:
                    date, value = parts
                    label = ''
                elif len(parts) == 3:
                    date, value, label = parts
                else:
                    raise ValueError("Each data point must be in the format 'date,value' or 'date,value,label'.")
                
                if series_name is None:
                    raise ValueError("Series name must be provided before data points.")

                try:
                    # Validate and convert date and value
                    value = float(value.strip())
                    date = date.strip()
                    if not date.isdigit() or len(date) != 4:  # Ensure date is a valid year
                        raise ValueError(f"Invalid date format: {date}")
                    date = f"{date}-01-01"  # Convert year to full date format for consistency
                    date = pd.to_datetime(date, format='%Y-%m-%d', errors='coerce')
                    if date is pd.NaT:
                        raise ValueError(f"Could not parse date: {date}")
                except ValueError as e:
                    raise ValueError(f"Error parsing data '{token}': {e}")
                
                data.append({'series': series_name, 'date': date, 'value': value, 'label': label})
            else:
                series_name = token

        return pd.DataFrame(data)

    def format_df_to_input(self, df):
        formatted_data = []
        for series, group in df.groupby('series'):
            series_data = [f"{series} {date},{value},{label}" for date, value, label in zip(group['date'].dt.strftime('%Y-%m-%d'), group['value'], group['label'])]
            formatted_data.append(" ".join(series_data))
        return " ".join(formatted_data)

if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = TimelineGraphApp()
    ex.show()
    sys.exit(app.exec_())
