import sys
import numpy as np
from PyQt5 import QtWidgets
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QPushButton
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import tensorflow as tf  # Use PyTorch if preferred

class NeuralNetworkApp(QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()
        self.generate_data()
        self.train_model()
        self.plot_decision_boundary()

    def initUI(self):
        self.setWindowTitle('Neural Network Classifier')

        # Set up the layout
        self.layout = QVBoxLayout()
        self.setLayout(self.layout)

        # Add matplotlib figure
        self.figure = Figure()
        self.canvas = FigureCanvas(self.figure)
        self.layout.addWidget(self.canvas)

        # Add button to retrain
        self.button = QPushButton('Retrain Model')
        self.button.clicked.connect(self.on_click)
        self.layout.addWidget(self.button)

    def generate_data(self):
        # Generate synthetic data
        np.random.seed(0)
        self.num_samples = 500
        self.X = np.random.randn(self.num_samples, 2)
        self.y = (self.X[:, 0] * self.X[:, 1] > 0).astype(int)

    def train_model(self):
        # Build and train the neural network model
        self.model = tf.keras.Sequential([
            tf.keras.layers.Dense(10, activation='relu', input_shape=(2,)),
            tf.keras.layers.Dense(2, activation='softmax')
        ])
        self.model.compile(optimizer='adam',
                           loss='sparse_categorical_crossentropy',
                           metrics=['accuracy'])
        self.model.fit(self.X, self.y, epochs=50, verbose=0)

    def plot_decision_boundary(self):
        # Clear the previous figure
        self.figure.clear()
        ax = self.figure.add_subplot(111)

        # Plot the original data
        scatter = ax.scatter(self.X[:, 0], self.X[:, 1], c=self.y, cmap='bwr', alpha=0.5)

        # Create a mesh grid for plotting decision boundary
        x_min, x_max = ax.get_xlim()
        y_min, y_max = ax.get_ylim()
        xx, yy = np.meshgrid(np.linspace(x_min, x_max, 100),
                             np.linspace(y_min, y_max, 100))
        grid = np.c_[xx.ravel(), yy.ravel()]
        predictions = self.model.predict(grid)
        Z = np.argmax(predictions, axis=1).reshape(xx.shape)

        # Plot the decision boundary
        ax.contourf(xx, yy, Z, alpha=0.2, cmap='bwr')

        ax.set_xlabel('Feature 1')
        ax.set_ylabel('Feature 2')
        ax.set_title('Neural Network Decision Boundary')

        # Refresh the canvas
        self.canvas.draw()

    def on_click(self):
        # Retrain the model with new data on button click
        self.generate_data()
        self.train_model()
        self.plot_decision_boundary()

def main():
    app = QApplication(sys.argv)
    ex = NeuralNetworkApp()
    ex.show()
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()
