import sys
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QLineEdit, QComboBox, QGridLayout, QColorDialog
)
from PyQt5.QtWidgets import QCheckBox
from PyQt5.QtCore import Qt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import numpy as np
from mpl_toolkits.mplot3d import Axes3D

class MatplotlibExplorer(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Intuitive Matplotlib Explorer')
        self.setGeometry(100, 100, 1400, 900)
        self.plot_types = ["Line Plot", "Scatter Plot", "Bar Chart", "Histogram", "Pie Chart", "3D Plot"]
        self.data = {
            'x': np.linspace(0, 10, 100),
            'y': np.sin(np.linspace(0, 10, 100)),
            'z': np.cos(np.linspace(0, 10, 100))
        }
        self.color = 'blue'
        self.marker = 'o'
        self.show_grid = True
        self.draggable_values = {
            'amplitude': 1.0,
            'frequency': 1.0,
            'phase': 0.0
        }
        self.initUI()
        self.setup_draggable_controls()
    
    def initUI(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QHBoxLayout()
        control_layout = QVBoxLayout()
        plot_layout = QVBoxLayout()

        # Enhanced Control Panel
        control_grid = QGridLayout()
        
        plot_type_label = QLabel("Plot Type:")
        self.plot_type_combo = QComboBox()
        self.plot_type_combo.addItems([
            "Line Plot", "Scatter Plot", "Bar Chart", "Histogram", "Pie Chart", "3D Plot",
            "Contour Plot", "Heatmap"
        ])
        self.plot_type_combo.currentTextChanged.connect(self.on_plot_type_changed)

        x_data_label = QLabel("X Data:")
        self.x_data_input = QLineEdit()
        y_data_label = QLabel("Y Data:")
        self.y_data_input = QLineEdit()
        z_data_label = QLabel("Z Data:")
        self.z_data_input = QLineEdit()

        self.color_button = QPushButton("Choose Color")
        self.color_button.clicked.connect(self.choose_color)
        self.color = 'blue'

        self.marker_combo = QComboBox()
        self.marker_combo.addItems(['o', 's', '^', 'D', '*', 'p'])
        
        self.grid_checkbox = QCheckBox("Show Grid")
        self.grid_checkbox.setChecked(True)

        plot_button = QPushButton("Plot")
        plot_button.clicked.connect(self.update_plot)

        control_grid.addWidget(plot_type_label, 0, 0)
        control_grid.addWidget(self.plot_type_combo, 0, 1)
        control_grid.addWidget(x_data_label, 1, 0)
        control_grid.addWidget(self.x_data_input, 1, 1)
        control_grid.addWidget(y_data_label, 2, 0)
        control_grid.addWidget(self.y_data_input, 2, 1)
        control_grid.addWidget(z_data_label, 3, 0)
        control_grid.addWidget(self.z_data_input, 3, 1)
        control_grid.addWidget(self.color_button, 4, 0)
        control_grid.addWidget(self.marker_combo, 4, 1)
        control_grid.addWidget(self.grid_checkbox, 5, 0)
        control_grid.addWidget(plot_button, 5, 1)

        control_layout.addLayout(control_grid)
        control_layout.addStretch()

        # Matplotlib Canvas
        self.canvas = FigureCanvas(Figure(figsize=(8, 6)))
        self.ax = self.canvas.figure.add_subplot(111)

        plot_layout.addWidget(self.canvas)

        main_layout.addLayout(control_layout, 1)
        main_layout.addLayout(plot_layout, 3)

        central_widget.setLayout(main_layout)

        self.on_plot_type_changed()  # Initialize UI based on default plot type

    def on_plot_type_changed(self):
        plot_type = self.plot_type_combo.currentText()
        self.z_data_input.setEnabled(plot_type in ["3D Plot", "Contour Plot", "Heatmap"])
        self.marker_combo.setEnabled(plot_type in ["Line Plot", "Scatter Plot"])

    def choose_color(self):
        color = QColorDialog.getColor()
        if color.isValid():
            self.color = color.name()
            self.color_button.setStyleSheet(f"background-color: {self.color};")

    def parse_data(self, data_str):
        return np.array([float(i.strip()) for i in data_str.split(',') if i.strip()])

    def update_plot(self):
        plot_type = self.plot_type_combo.currentText()
        x_data = self.parse_data(self.x_data_input.text())
        y_data = self.parse_data(self.y_data_input.text())
        z_data = self.parse_data(self.z_data_input.text())

        self.canvas.figure.clear()

        if plot_type in ["3D Plot", "Contour Plot", "Heatmap"]:
            self.ax = self.canvas.figure.add_subplot(111, projection='3d')
        else:
            self.ax = self.canvas.figure.add_subplot(111)

        marker = self.marker_combo.currentText()

        if plot_type == "Line Plot":
            self.ax.plot(x_data, y_data, color=self.color, marker=marker)
        elif plot_type == "Scatter Plot":
            self.ax.scatter(x_data, y_data, color=self.color, marker=marker)
        elif plot_type == "Bar Chart":
            self.ax.bar(x_data, y_data, color=self.color)
        elif plot_type == "Histogram":
            self.ax.hist(x_data, bins='auto', color=self.color)
        elif plot_type == "Pie Chart":
            self.ax.pie(x_data, labels=y_data, autopct='%1.1f%%', colors=[self.color])
        elif plot_type == "3D Plot":
            self.ax.plot3D(x_data, y_data, z_data, color=self.color, marker=marker)
        elif plot_type == "Contour Plot":
            X, Y = np.meshgrid(x_data, y_data)
            self.ax.contour(X, Y, z_data.reshape(X.shape), cmap='viridis')
        elif plot_type == "Heatmap":
            X, Y = np.meshgrid(x_data, y_data)
            self.ax.contourf(X, Y, z_data.reshape(X.shape), cmap='viridis')

        if self.grid_checkbox.isChecked():
            self.ax.grid(True)

        self.ax.set_xlabel('X Axis')
        self.ax.set_ylabel('Y Axis')
        if plot_type in ["3D Plot", "Contour Plot", "Heatmap"]:
            self.ax.set_zlabel('Z Axis')

        self.canvas.draw()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setStyle('Fusion')  # Modern style
    window = MatplotlibExplorer()
    window.show()
    sys.exit(app.exec_())