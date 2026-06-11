import sys
import os
from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QPushButton, 
                             QLineEdit, QLabel, QMessageBox, QFileDialog, QColorDialog, QCheckBox, QInputDialog)
from PyQt5.QtGui import QColor
import pyqtgraph as pg
import numpy as np
import csv
from anthropic import Client

# Load your Anthropic API key from environment variables
anthropic_api_key = os.getenv('ANTHROPIC_API_KEY')
client = Client(api_key=anthropic_api_key)

class ScatterPlotApp(QWidget):
    def __init__(self):
        super().__init__()

        self.initUI()

    def initUI(self):
        self.setWindowTitle('Scatter Plot App')
        self.setGeometry(100, 100, 800, 600)

        layout = QVBoxLayout()

        # Instructions
        self.instructions = QLabel('Enter comma-separated values for X and Y, or (X,Y) pairs, and click "Generate Scatter Plot".')
        layout.addWidget(self.instructions)

        # Input fields for X and Y data
        self.x_input = QLineEdit(self)
        self.x_input.setPlaceholderText('Enter X values (e.g., 1,2,3,4)')
        layout.addWidget(self.x_input)

        self.y_input = QLineEdit(self)
        self.y_input.setPlaceholderText('Enter Y values (e.g., 10,20,30,40)')
        layout.addWidget(self.y_input)

        # Input field for (X, Y) pairs
        self.xy_input = QLineEdit(self)
        self.xy_input.setPlaceholderText('Enter (X,Y) pairs (e.g., (1,10),(2,20),(3,30))')
        layout.addWidget(self.xy_input)

        # Input field for GPT prompt
        self.gpt_input = QLineEdit(self)
        self.gpt_input.setPlaceholderText('Enter a description for the graph')
        layout.addWidget(self.gpt_input)

        # Button to query GPT and generate graph
        self.gpt_button = QPushButton('Generate Graph from GPT')
        self.gpt_button.clicked.connect(self.query_gpt)
        layout.addWidget(self.gpt_button)

        # Buttons for generating and customizing scatter plot
        self.plot_button = QPushButton('Generate Scatter Plot')
        self.plot_button.clicked.connect(self.generate_scatter_plot)
        layout.addWidget(self.plot_button)

        self.customize_button = QPushButton('Customize Plot')
        self.customize_button.clicked.connect(self.customize_plot)
        layout.addWidget(self.customize_button)

        self.save_button = QPushButton('Save Plot as Image')
        self.save_button.clicked.connect(self.save_plot)
        layout.addWidget(self.save_button)

        self.import_button = QPushButton('Import Data from CSV')
        self.import_button.clicked.connect(self.import_data)
        layout.addWidget(self.import_button)

        self.export_button = QPushButton('Export Data to CSV')
        self.export_button.clicked.connect(self.export_data)
        layout.addWidget(self.export_button)

        # Checkbox to add trendline
        self.trendline_checkbox = QCheckBox("Add Trendline")
        layout.addWidget(self.trendline_checkbox)

        # Plot widget with white background
        self.plot_widget = pg.PlotWidget()
        self.plot_widget.setBackground('w')
        layout.addWidget(self.plot_widget)

        self.setLayout(layout)

        # Default plot settings
        self.symbol = 'o'
        self.color = 'b'

    def generate_scatter_plot(self):
        x_values = self.x_input.text().split(',')
        y_values = self.y_input.text().split(',')
        xy_pairs = self.xy_input.text().split('),(')

        x = []
        y = []

        try:
            # Parse individual X and Y values if present
            if self.x_input.text() and self.y_input.text():
                x = [float(val) for val in x_values]
                y = [float(val) for val in y_values]

            # Parse (X, Y) pairs if present
            if self.xy_input.text():
                for pair in xy_pairs:
                    pair = pair.replace('(', '').replace(')', '')
                    if pair:  # Skip empty values
                        try:
                            x_val, y_val = pair.split(',')
                            x.append(float(x_val))
                            y.append(float(y_val))
                        except ValueError:
                            raise ValueError(f"Invalid pair: {pair}")

            if len(x) != len(y):
                raise ValueError("The number of X and Y values must be the same.")

            self.plot_widget.clear()
            scatter_plot = self.plot_widget.plot(x, y, pen=None, symbol=self.symbol, symbolBrush=self.color)  # Scatter plot

            # Add trendline if checkbox is checked
            if self.trendline_checkbox.isChecked():
                self.add_trendline(x, y)

            # Ensure the plot zoom includes all scatter plots
            self.plot_widget.autoRange()

        except ValueError as e:
            QMessageBox.critical(self, 'Input Error', f'Invalid input: {e}')
        except Exception as e:
            QMessageBox.critical(self, 'Error', f'An unexpected error occurred: {e}')

    def add_trendline(self, x, y):
        try:
            # Fit a line to the data
            coefficients = np.polyfit(x, y, 1)
            polynomial = np.poly1d(coefficients)
            trendline_y = polynomial(x)

            # Plot the trendline
            self.plot_widget.plot(x, trendline_y, pen=pg.mkPen('r', width=2))

            # Display the trendline formula
            formula = f"y = {coefficients[0]:.2f}x + {coefficients[1]:.2f}"
            QMessageBox.information(self, "Trendline Formula", formula)
        except Exception as e:
            QMessageBox.critical(self, 'Error', f'An error occurred while adding the trendline: {e}')

    def customize_plot(self):
        try:
            # Choose symbol
            symbols = ['o', 't', 's', 'd', '+']
            symbol, ok = QInputDialog.getItem(self, 'Select Symbol', 'Symbols:', symbols, 0, False)
            if ok:
                self.symbol = symbol

            # Choose color
            color = QColorDialog.getColor()
            if color.isValid():
                self.color = color.name()

        except Exception as e:
            QMessageBox.critical(self, 'Error', f'An error occurred while customizing the plot: {e}')

    def save_plot(self):
        options = QFileDialog.Options()
        file_path, _ = QFileDialog.getSaveFileName(self, "Save Plot as Image", "", "PNG Files (*.png);;All Files (*)", options=options)
        if file_path:
            exporter = pg.exporters.ImageExporter(self.plot_widget.plotItem)
            exporter.export(file_path)

    def import_data(self):
        options = QFileDialog.Options()
        file_path, _ = QFileDialog.getOpenFileName(self, "Import Data from CSV", "", "CSV Files (*.csv);;All Files (*)", options=options)
        if file_path:
            try:
                with open(file_path, 'r') as csvfile:
                    reader = csv.reader(csvfile)
                    x = []
                    y = []
                    for row in reader:
                        if len(row) != 2:
                            raise ValueError("CSV file must contain exactly two columns.")
                        x.append(float(row[0]))
                        y.append(float(row[1]))
                    self.x_input.setText(','.join(map(str, x)))
                    self.y_input.setText(','.join(map(str, y)))
            except Exception as e:
                QMessageBox.critical(self, 'Error', f'Failed to import data: {e}')

    def export_data(self):
        options = QFileDialog.Options()
        file_path, _ = QFileDialog.getSaveFileName(self, "Export Data to CSV", "", "CSV Files (*.csv);;All Files (*)", options=options)
        if file_path:
            try:
                x_values = self.x_input.text().split(',')
                y_values = self.y_input.text().split(',')
                x = [float(val) for val in x_values]
                y = [float(val) for val in y_values]

                with open(file_path, 'w', newline='') as csvfile:
                    writer = csv.writer(csvfile)
                    writer.writerow(['X', 'Y'])
                    for i in range(len(x)):
                        writer.writerow([x[i], y[i]])
            except Exception as e:
                QMessageBox.critical(self, 'Error', f'Failed to export data: {e}')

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
                system="You are a graphing calculator. Based on the input only output in this exact format x and y values (X,Y),(X,Y), etc. Do not include any explanation or other text.",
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

if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = ScatterPlotApp()
    ex.show()
    sys.exit(app.exec_())
