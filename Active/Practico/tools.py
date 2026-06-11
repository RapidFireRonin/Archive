import matplotlib.pyplot as plt
import os
from datetime import datetime
from typing import List # Required for older python versions, or use list[str] in 3.9+

def create_data_graph(title: str, x_labels: List[str], y_values: List[float], graph_type: str = "bar"):
    """
    Creates a professional graph and saves it as a PNG file.
    
    Args:
        title: The title of the chart.
        x_labels: A list of strings for the X-axis (e.g. ["Jan", "Feb"]).
        y_values: A list of numbers for the Y-axis (e.g. [10.5, 20.0]).
        graph_type: The type of graph ('bar', 'line', or 'scatter').
    """
    try:
        plt.figure(figsize=(10, 6))
        
        # Ensure values are floats/ints
        y_values = [float(v) for v in y_values]
        
        if graph_type.lower() == "bar":
            plt.bar(x_labels, y_values, color='skyblue', edgecolor='navy')
        elif graph_type.lower() == "line":
            plt.plot(x_labels, y_values, marker='o', linestyle='-', color='red')
        elif graph_type.lower() == "scatter":
            plt.scatter(x_labels, y_values, color='green')
        
        plt.title(title, fontsize=14)
        plt.xticks(rotation=45)
        plt.tight_layout()
        plt.grid(True, linestyle='--', alpha=0.7)
        
        # Save with unique filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"graph_{timestamp}.png"
        filepath = os.path.abspath(filename)
        
        plt.savefig(filepath)
        plt.close() 
        
        return f"SUCCESS: Graph saved at {filepath}. Path is ready for RPA use."
    except Exception as e:
        return f"ERROR creating graph: {str(e)}"

def get_current_directory_files():
    """Returns a list of files in the current directory."""
    return os.listdir(os.getcwd())

# Explicitly export for the main script
AI_TOOLS = [create_data_graph, get_current_directory_files]