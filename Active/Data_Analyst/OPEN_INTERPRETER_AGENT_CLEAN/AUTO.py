#!/usr/bin/env python3
import sys
from PyQt5.QtWidgets import QApplication, QWidget, QLineEdit, QPushButton, QLabel, QVBoxLayout, QHBoxLayout

class CalculatorApp(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        # Input fields for numbers
        self.input1 = QLineEdit()
        self.input2 = QLineEdit()

        # Buttons for addition and subtraction
        self.add_button = QPushButton("Add")
        self.sub_button = QPushButton("Subtract")
        
        # Label to display the result
        self.result_label = QLabel("Result: ")

        # Connect buttons to their functions
        self.add_button.clicked.connect(self.do_add)
        self.sub_button.clicked.connect(self.do_subtract)

        # Layouts
        h_layout = QHBoxLayout()
        h_layout.addWidget(self.input1)
        h_layout.addWidget(self.input2)

        btn_layout = QHBoxLayout()
        btn_layout.addWidget(self.add_button)
        btn_layout.addWidget(self.sub_button)

        v_layout = QVBoxLayout()
        v_layout.addLayout(h_layout)
        v_layout.addLayout(btn_layout)
        v_layout.addWidget(self.result_label)

        self.setLayout(v_layout)
        self.setWindowTitle("Addition and Subtraction Calculator")

    def do_add(self):
        try:
            a = float(self.input1.text())
            b = float(self.input2.text())
            result = a + b
            self.result_label.setText(f"Result: {result}")
        except ValueError:
            self.result_label.setText("Invalid Input!")

    def do_subtract(self):
        try:
            a = float(self.input1.text())
            b = float(self.input2.text())
            result = a - b
            self.result_label.setText(f"Result: {result}")
        except ValueError:
            self.result_label.setText("Invalid Input!")


def main():
    app = QApplication(sys.argv)
    window = CalculatorApp()
    window.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
