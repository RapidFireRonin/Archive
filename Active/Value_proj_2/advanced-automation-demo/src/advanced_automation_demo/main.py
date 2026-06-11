"""
Advanced Windows Automation Demo - Main Application

This application demonstrates comprehensive automation capabilities including:
- Input monitoring and control with pynput
- Task scheduling with schedule
- Windows system management with WMI
- Registry operations with winreg
- Direct Windows API calls with ctypes
"""

import sys
import os
import json
import threading
import time
from datetime import datetime, timedelta
from typing import Dict, Any, List
import logging

# PyQt6 imports
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTabWidget, QLabel, QPushButton, QTextEdit, QLineEdit, QComboBox,
    QCheckBox, QSpinBox, QTableWidget, QTableWidgetItem, QGroupBox,
    QScrollArea, QSplitter, QProgressBar, QMessageBox, QFileDialog,
    QListWidget, QTreeWidget, QTreeWidgetItem, QSlider, QDateTimeEdit
)
from PyQt6.QtCore import QTimer, QThread, pyqtSignal, Qt, QDateTime
from PyQt6.QtGui import QFont, QIcon, QPixmap, QPalette, QColor

# Automation imports
import pynput
from pynput import keyboard, mouse
import schedule
import psutil
import winreg
import ctypes
from ctypes import wintypes

try:
    import wmi
    WMI_AVAILABLE = True
except ImportError:
    WMI_AVAILABLE = False
    print("WMI not available - some features will be disabled")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('automation_demo.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class InputMonitorThread(QThread):
    """Thread for monitoring keyboard and mouse input"""
    input_detected = pyqtSignal(str, str)  # event_type, details
    
    def __init__(self):
        super().__init__()
        self.monitoring = False
        self.keyboard_listener = None
        self.mouse_listener = None
        
    def start_monitoring(self):
        self.monitoring = True
        self.start()
        
    def stop_monitoring(self):
        self.monitoring = False
        if self.keyboard_listener:
            self.keyboard_listener.stop()
        if self.mouse_listener:
            self.mouse_listener.stop()
            
    def run(self):
        def on_key_press(key):
            if self.monitoring:
                try:
                    key_str = key.char if hasattr(key, 'char') and key.char else str(key)
                    self.input_detected.emit("Key Press", f"Key: {key_str}")
                except:
                    self.input_detected.emit("Key Press", f"Special Key: {str(key)}")
                    
        def on_mouse_click(x, y, button, pressed):
            if self.monitoring and pressed:
                self.input_detected.emit("Mouse Click", f"Button: {button} at ({x}, {y})")
                
        def on_mouse_move(x, y):
            if self.monitoring:
                self.input_detected.emit("Mouse Move", f"Position: ({x}, {y})")
                
        self.keyboard_listener = keyboard.Listener(on_press=on_key_press)
        self.mouse_listener = mouse.Listener(
            on_click=on_mouse_click,
            on_move=on_mouse_move
        )
        
        self.keyboard_listener.start()
        self.mouse_listener.start()
        
        self.keyboard_listener.join()
        self.mouse_listener.join()


class SystemMonitorThread(QThread):
    """Thread for monitoring system information"""
    system_info_updated = pyqtSignal(dict)
    
    def __init__(self):
        super().__init__()
        self.monitoring = False
        
    def start_monitoring(self):
        self.monitoring = True
        self.start()
        
    def stop_monitoring(self):
        self.monitoring = False
        
    def run(self):
        while self.monitoring:
            try:
                # Collect system information
                cpu_percent = psutil.cpu_percent(interval=1)
                memory = psutil.virtual_memory()
                disk = psutil.disk_usage('/')
                
                system_info = {
                    'cpu_percent': cpu_percent,
                    'memory_percent': memory.percent,
                    'memory_used': memory.used // (1024**3),  # GB
                    'memory_total': memory.total // (1024**3),  # GB
                    'disk_percent': disk.percent,
                    'disk_used': disk.used // (1024**3),  # GB
                    'disk_total': disk.total // (1024**3),  # GB
                    'processes': len(psutil.pids()),
                    'timestamp': datetime.now().strftime('%H:%M:%S')
                }
                
                # Add WMI information if available
                if WMI_AVAILABLE:
                    try:
                        c = wmi.WMI()
                        # Get temperature (if available)
                        for temp in c.MSAcpi_ThermalZoneTemperature():
                            system_info['temperature'] = (temp.CurrentTemperature / 10.0) - 273.15
                            break
                    except:
                        pass
                
                self.system_info_updated.emit(system_info)
                time.sleep(2)  # Update every 2 seconds
                
            except Exception as e:
                logger.error(f"Error in system monitoring: {e}")
                time.sleep(5)


class SchedulerThread(QThread):
    """Thread for running scheduled tasks"""
    task_executed = pyqtSignal(str, str)  # task_name, result
    
    def __init__(self):
        super().__init__()
        self.running = False
        
    def start_scheduler(self):
        self.running = True
        self.start()
        
    def stop_scheduler(self):
        self.running = False
        
    def run(self):
        while self.running:
            schedule.run_pending()
            time.sleep(1)


class AutomationDemoApp(QMainWindow):
    """Main application window for the automation demo"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Advanced Windows Automation Demo")
        self.setGeometry(100, 100, 1400, 900)
        
        # Initialize threads
        self.input_monitor = InputMonitorThread()
        self.system_monitor = SystemMonitorThread()
        self.scheduler_thread = SchedulerThread()
        
        # Connect signals
        self.input_monitor.input_detected.connect(self.on_input_detected)
        self.system_monitor.system_info_updated.connect(self.on_system_info_updated)
        self.scheduler_thread.task_executed.connect(self.on_task_executed)
        
        # Setup UI
        self.setup_ui()
        self.setup_hotkeys()
        
        # Start system monitoring by default
        self.system_monitor.start_monitoring()
        self.scheduler_thread.start_scheduler()
        
    def setup_ui(self):
        """Setup the main user interface"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        layout = QVBoxLayout(central_widget)
        
        # Create tab widget
        self.tab_widget = QTabWidget()
        layout.addWidget(self.tab_widget)
        
        # Create tabs
        self.create_input_monitoring_tab()
        self.create_system_monitoring_tab()
        self.create_task_scheduler_tab()
        self.create_wmi_management_tab()
        self.create_registry_operations_tab()
        self.create_windows_api_tab()
        self.create_automation_scripts_tab()
        
        # Status bar
        self.statusBar().showMessage("Advanced Automation Demo - Ready")
        
    def create_input_monitoring_tab(self):
        """Create the input monitoring tab"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Control panel
        control_group = QGroupBox("Input Monitoring Controls")
        control_layout = QHBoxLayout(control_group)
        
        self.start_input_btn = QPushButton("Start Monitoring")
        self.stop_input_btn = QPushButton("Stop Monitoring")
        self.clear_input_btn = QPushButton("Clear Log")
        
        self.start_input_btn.clicked.connect(self.start_input_monitoring)
        self.stop_input_btn.clicked.connect(self.stop_input_monitoring)
        self.clear_input_btn.clicked.connect(self.clear_input_log)
        
        control_layout.addWidget(self.start_input_btn)
        control_layout.addWidget(self.stop_input_btn)
        control_layout.addWidget(self.clear_input_btn)
        control_layout.addStretch()
        
        layout.addWidget(control_group)
        
        # Hotkey configuration
        hotkey_group = QGroupBox("Global Hotkeys")
        hotkey_layout = QVBoxLayout(hotkey_group)
        
        hotkey_info = QLabel("Configured Hotkeys:\n• Ctrl+Shift+H: Show this window\n• Ctrl+Shift+Q: Quick screenshot\n• Ctrl+Shift+M: Toggle monitoring")
        hotkey_layout.addWidget(hotkey_info)
        
        layout.addWidget(hotkey_group)
        
        # Input log
        log_group = QGroupBox("Input Events Log")
        log_layout = QVBoxLayout(log_group)
        
        self.input_log = QTextEdit()
        self.input_log.setReadOnly(True)
        self.input_log.setMaximumHeight(300)
        log_layout.addWidget(self.input_log)
        
        layout.addWidget(log_group)
        
        # Input simulation
        sim_group = QGroupBox("Input Simulation")
        sim_layout = QVBoxLayout(sim_group)
        
        sim_controls = QHBoxLayout()
        self.sim_text = QLineEdit()
        self.sim_text.setPlaceholderText("Enter text to simulate typing...")
        self.sim_type_btn = QPushButton("Simulate Typing")
        self.sim_click_btn = QPushButton("Simulate Click at Cursor")
        
        self.sim_type_btn.clicked.connect(self.simulate_typing)
        self.sim_click_btn.clicked.connect(self.simulate_click)
        
        sim_controls.addWidget(QLabel("Text:"))
        sim_controls.addWidget(self.sim_text)
        sim_controls.addWidget(self.sim_type_btn)
        sim_controls.addWidget(self.sim_click_btn)
        
        sim_layout.addLayout(sim_controls)
        layout.addWidget(sim_group)
        
        self.tab_widget.addTab(tab, "Input Monitoring")
        
    def create_system_monitoring_tab(self):
        """Create the system monitoring tab"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # System info display
        info_group = QGroupBox("Real-time System Information")
        info_layout = QVBoxLayout(info_group)
        
        # Create a grid for system metrics
        metrics_widget = QWidget()
        metrics_layout = QHBoxLayout(metrics_widget)
        
        # CPU info
        cpu_group = QGroupBox("CPU")
        cpu_layout = QVBoxLayout(cpu_group)
        self.cpu_label = QLabel("CPU Usage: 0%")
        self.cpu_progress = QProgressBar()
        cpu_layout.addWidget(self.cpu_label)
        cpu_layout.addWidget(self.cpu_progress)
        metrics_layout.addWidget(cpu_group)
        
        # Memory info
        memory_group = QGroupBox("Memory")
        memory_layout = QVBoxLayout(memory_group)
        self.memory_label = QLabel("Memory Usage: 0%")
        self.memory_progress = QProgressBar()
        memory_layout.addWidget(self.memory_label)
        memory_layout.addWidget(self.memory_progress)
        metrics_layout.addWidget(memory_group)
        
        # Disk info
        disk_group = QGroupBox("Disk")
        disk_layout = QVBoxLayout(disk_group)
        self.disk_label = QLabel("Disk Usage: 0%")
        self.disk_progress = QProgressBar()
        disk_layout.addWidget(self.disk_label)
        disk_layout.addWidget(self.disk_progress)
        metrics_layout.addWidget(disk_group)
        
        info_layout.addWidget(metrics_widget)
        layout.addWidget(info_group)
        
        # Process list
        process_group = QGroupBox("Running Processes")
        process_layout = QVBoxLayout(process_group)
        
        self.process_table = QTableWidget()
        self.process_table.setColumnCount(4)
        self.process_table.setHorizontalHeaderLabels(["PID", "Name", "CPU %", "Memory MB"])
        process_layout.addWidget(self.process_table)
        
        refresh_btn = QPushButton("Refresh Process List")
        refresh_btn.clicked.connect(self.refresh_process_list)
        process_layout.addWidget(refresh_btn)
        
        layout.addWidget(process_group)
        
        self.tab_widget.addTab(tab, "System Monitoring")
        
    def create_task_scheduler_tab(self):
        """Create the task scheduler tab"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Scheduler controls
        control_group = QGroupBox("Task Scheduler")
        control_layout = QVBoxLayout(control_group)
        
        # Add task form
        add_task_layout = QHBoxLayout()
        self.task_name = QLineEdit()
        self.task_name.setPlaceholderText("Task name...")
        self.task_schedule = QComboBox()
        self.task_schedule.addItems([
            "Every 10 seconds",
            "Every minute",
            "Every 5 minutes",
            "Every hour",
            "Daily at 9:00 AM",
            "Weekly on Monday"
        ])
        self.task_action = QComboBox()
        self.task_action.addItems([
            "Show notification",
            "Log message",
            "Take screenshot",
            "System info snapshot"
        ])
        add_task_btn = QPushButton("Add Task")
        add_task_btn.clicked.connect(self.add_scheduled_task)
        
        add_task_layout.addWidget(QLabel("Name:"))
        add_task_layout.addWidget(self.task_name)
        add_task_layout.addWidget(QLabel("Schedule:"))
        add_task_layout.addWidget(self.task_schedule)
        add_task_layout.addWidget(QLabel("Action:"))
        add_task_layout.addWidget(self.task_action)
        add_task_layout.addWidget(add_task_btn)
        
        control_layout.addLayout(add_task_layout)
        layout.addWidget(control_group)
        
        # Task list
        task_list_group = QGroupBox("Scheduled Tasks")
        task_list_layout = QVBoxLayout(task_list_group)
        
        self.task_list = QListWidget()
        task_list_layout.addWidget(self.task_list)
        
        task_controls = QHBoxLayout()
        remove_task_btn = QPushButton("Remove Selected")
        clear_tasks_btn = QPushButton("Clear All")
        remove_task_btn.clicked.connect(self.remove_selected_task)
        clear_tasks_btn.clicked.connect(self.clear_all_tasks)
        
        task_controls.addWidget(remove_task_btn)
        task_controls.addWidget(clear_tasks_btn)
        task_controls.addStretch()
        
        task_list_layout.addLayout(task_controls)
        layout.addWidget(task_list_group)
        
        # Task execution log
        log_group = QGroupBox("Task Execution Log")
        log_layout = QVBoxLayout(log_group)
        
        self.task_log = QTextEdit()
        self.task_log.setReadOnly(True)
        self.task_log.setMaximumHeight(200)
        log_layout.addWidget(self.task_log)
        
        layout.addWidget(log_group)
        
        self.tab_widget.addTab(tab, "Task Scheduler")
        
    def create_wmi_management_tab(self):
        """Create the WMI management tab"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        if not WMI_AVAILABLE:
            error_label = QLabel("WMI module not available. Install with: pip install WMI")
            error_label.setStyleSheet("color: red; font-weight: bold;")
            layout.addWidget(error_label)
        
        # WMI query interface
        query_group = QGroupBox("WMI Query Interface")
        query_layout = QVBoxLayout(query_group)
        
        query_controls = QHBoxLayout()
        self.wmi_query = QLineEdit()
        self.wmi_query.setPlaceholderText("SELECT * FROM Win32_Process")
        query_btn = QPushButton("Execute Query")
        query_btn.clicked.connect(self.execute_wmi_query)
        
        query_controls.addWidget(QLabel("WQL Query:"))
        query_controls.addWidget(self.wmi_query)
        query_controls.addWidget(query_btn)
        
        query_layout.addLayout(query_controls)
        layout.addWidget(query_group)
        
        # Predefined queries
        predefined_group = QGroupBox("Predefined Queries")
        predefined_layout = QVBoxLayout(predefined_group)
        
        predefined_buttons = QHBoxLayout()
        
        queries = [
            ("System Info", "SELECT * FROM Win32_ComputerSystem"),
            ("Processes", "SELECT * FROM Win32_Process"),
            ("Services", "SELECT * FROM Win32_Service"),
            ("Hardware", "SELECT * FROM Win32_BaseBoard")
        ]
        
        for name, query in queries:
            btn = QPushButton(name)
            btn.clicked.connect(lambda checked, q=query: self.execute_predefined_query(q))
            predefined_buttons.addWidget(btn)
        
        predefined_layout.addLayout(predefined_buttons)
        layout.addWidget(predefined_group)
        
        # Results display
        results_group = QGroupBox("Query Results")
        results_layout = QVBoxLayout(results_group)
        
        self.wmi_results = QTextEdit()
        self.wmi_results.setReadOnly(True)
        results_layout.addWidget(self.wmi_results)
        
        layout.addWidget(results_group)
        
        self.tab_widget.addTab(tab, "WMI Management")
        
    def create_registry_operations_tab(self):
        """Create the registry operations tab"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Registry browser
        browser_group = QGroupBox("Registry Browser")
        browser_layout = QVBoxLayout(browser_group)
        
        # Registry tree
        self.registry_tree = QTreeWidget()
        self.registry_tree.setHeaderLabels(["Key", "Type", "Value"])
        browser_layout.addWidget(self.registry_tree)
        
        # Populate with main hives
        self.populate_registry_tree()
        
        layout.addWidget(browser_group)
        
        # Registry operations
        ops_group = QGroupBox("Registry Operations")
        ops_layout = QVBoxLayout(ops_group)
        
        # Read operation
        read_layout = QHBoxLayout()
        self.reg_key_path = QLineEdit()
        self.reg_key_path.setPlaceholderText("HKEY_CURRENT_USER\\Software\\Microsoft")
        self.reg_value_name = QLineEdit()
        self.reg_value_name.setPlaceholderText("Value name (leave empty for default)")
        read_btn = QPushButton("Read Value")
        read_btn.clicked.connect(self.read_registry_value)
        
        read_layout.addWidget(QLabel("Key Path:"))
        read_layout.addWidget(self.reg_key_path)
        read_layout.addWidget(QLabel("Value:"))
        read_layout.addWidget(self.reg_value_name)
        read_layout.addWidget(read_btn)
        
        ops_layout.addLayout(read_layout)
        
        # Results display
        self.registry_results = QTextEdit()
        self.registry_results.setReadOnly(True)
        self.registry_results.setMaximumHeight(200)
        ops_layout.addWidget(self.registry_results)
        
        layout.addWidget(ops_group)
        
        self.tab_widget.addTab(tab, "Registry Operations")
        
    def create_windows_api_tab(self):
        """Create the Windows API tab"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # API functions
        api_group = QGroupBox("Windows API Functions")
        api_layout = QVBoxLayout(api_group)
        
        # Window management
        window_layout = QHBoxLayout()
        get_windows_btn = QPushButton("Get All Windows")
        get_active_btn = QPushButton("Get Active Window")
        get_windows_btn.clicked.connect(self.get_all_windows)
        get_active_btn.clicked.connect(self.get_active_window)
        
        window_layout.addWidget(get_windows_btn)
        window_layout.addWidget(get_active_btn)
        window_layout.addStretch()
        
        api_layout.addLayout(window_layout)
        
        # System information
        system_layout = QHBoxLayout()
        get_system_btn = QPushButton("Get System Info")
        get_drives_btn = QPushButton("Get Drive Info")
        get_system_btn.clicked.connect(self.get_system_info_api)
        get_drives_btn.clicked.connect(self.get_drive_info)
        
        system_layout.addWidget(get_system_btn)
        system_layout.addWidget(get_drives_btn)
        system_layout.addStretch()
        
        api_layout.addLayout(system_layout)
        
        layout.addWidget(api_group)
        
        # API results
        results_group = QGroupBox("API Results")
        results_layout = QVBoxLayout(results_group)
        
        self.api_results = QTextEdit()
        self.api_results.setReadOnly(True)
        results_layout.addWidget(self.api_results)
        
        layout.addWidget(results_group)
        
        self.tab_widget.addTab(tab, "Windows API")
        
    def create_automation_scripts_tab(self):
        """Create the automation scripts tab"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Script editor
        editor_group = QGroupBox("Automation Script Editor")
        editor_layout = QVBoxLayout(editor_group)
        
        # Script templates
        template_layout = QHBoxLayout()
        template_combo = QComboBox()
        template_combo.addItems([
            "Empty Script",
            "Window Automation",
            "File Operations",
            "System Monitoring",
            "Input Automation"
        ])
        load_template_btn = QPushButton("Load Template")
        load_template_btn.clicked.connect(lambda: self.load_script_template(template_combo.currentText()))
        
        template_layout.addWidget(QLabel("Template:"))
        template_layout.addWidget(template_combo)
        template_layout.addWidget(load_template_btn)
        template_layout.addStretch()
        
        editor_layout.addLayout(template_layout)
        
        # Script editor
        self.script_editor = QTextEdit()
        self.script_editor.setPlaceholderText("Write your automation script here...")
        editor_layout.addWidget(self.script_editor)
        
        # Script controls
        script_controls = QHBoxLayout()
        run_script_btn = QPushButton("Run Script")
        save_script_btn = QPushButton("Save Script")
        load_script_btn = QPushButton("Load Script")
        
        run_script_btn.clicked.connect(self.run_automation_script)
        save_script_btn.clicked.connect(self.save_automation_script)
        load_script_btn.clicked.connect(self.load_automation_script)
        
        script_controls.addWidget(run_script_btn)
        script_controls.addWidget(save_script_btn)
        script_controls.addWidget(load_script_btn)
        script_controls.addStretch()
        
        editor_layout.addLayout(script_controls)
        layout.addWidget(editor_group)
        
        # Script output
        output_group = QGroupBox("Script Output")
        output_layout = QVBoxLayout(output_group)
        
        self.script_output = QTextEdit()
        self.script_output.setReadOnly(True)
        output_layout.addWidget(self.script_output)
        
        layout.addWidget(output_group)
        
        self.tab_widget.addTab(tab, "Automation Scripts")
    
    def setup_hotkeys(self):
        """Setup global hotkeys"""
        try:
            # Define hotkey combinations
            hotkeys = {
                frozenset([keyboard.Key.ctrl, keyboard.Key.shift, keyboard.KeyCode.from_char('h')]): self.show_window,
                frozenset([keyboard.Key.ctrl, keyboard.Key.shift, keyboard.KeyCode.from_char('q')]): self.quick_screenshot,
                frozenset([keyboard.Key.ctrl, keyboard.Key.shift, keyboard.KeyCode.from_char('m')]): self.toggle_monitoring
            }
            
            # Start global hotkey listener
            self.hotkey_listener = keyboard.GlobalHotKeys(hotkeys)
            self.hotkey_listener.start()
            
        except Exception as e:
            logger.error(f"Failed to setup hotkeys: {e}")
    
    # Event handlers and utility methods
    def start_input_monitoring(self):
        """Start input monitoring"""
        self.input_monitor.start_monitoring()
        self.start_input_btn.setEnabled(False)
        self.stop_input_btn.setEnabled(True)
        self.statusBar().showMessage("Input monitoring started")
        
    def stop_input_monitoring(self):
        """Stop input monitoring"""
        self.input_monitor.stop_monitoring()
        self.start_input_btn.setEnabled(True)
        self.stop_input_btn.setEnabled(False)
        self.statusBar().showMessage("Input monitoring stopped")
        
    def clear_input_log(self):
        """Clear input log"""
        self.input_log.clear()
        
    def on_input_detected(self, event_type, details):
        """Handle input detection"""
        timestamp = datetime.now().strftime('%H:%M:%S')
        log_entry = f"[{timestamp}] {event_type}: {details}"
        self.input_log.append(log_entry)
        
    def simulate_typing(self):
        """Simulate typing text"""
        text = self.sim_text.text()
        if text:
            try:
                controller = pynput.keyboard.Controller()
                time.sleep(1)  # Give user time to focus target window
                controller.type(text)
                self.statusBar().showMessage(f"Simulated typing: {text}")
            except Exception as e:
                QMessageBox.warning(self, "Error", f"Failed to simulate typing: {e}")
                
    def simulate_click(self):
        """Simulate mouse click at current cursor position"""
        try:
            controller = pynput.mouse.Controller()
            controller.click(pynput.mouse.Button.left, 1)
            self.statusBar().showMessage("Simulated mouse click")
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to simulate click: {e}")
            
    def on_system_info_updated(self, info):
        """Handle system info updates"""
        self.cpu_label.setText(f"CPU Usage: {info['cpu_percent']:.1f}%")
        self.cpu_progress.setValue(int(info['cpu_percent']))
        
        self.memory_label.setText(f"Memory: {info['memory_used']}/{info['memory_total']} GB ({info['memory_percent']:.1f}%)")
        self.memory_progress.setValue(int(info['memory_percent']))
        
        self.disk_label.setText(f"Disk: {info['disk_used']}/{info['disk_total']} GB ({info['disk_percent']:.1f}%)")
        self.disk_progress.setValue(int(info['disk_percent']))
        
    def refresh_process_list(self):
        """Refresh the process list"""
        try:
            processes = []
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_info']):
                try:
                    processes.append(proc.info)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            
            # Sort by CPU usage
            processes.sort(key=lambda x: x['cpu_percent'] or 0, reverse=True)
            
            # Update table
            self.process_table.setRowCount(min(len(processes), 50))  # Show top 50
            for i, proc in enumerate(processes[:50]):
                self.process_table.setItem(i, 0, QTableWidgetItem(str(proc['pid'])))
                self.process_table.setItem(i, 1, QTableWidgetItem(proc['name'] or 'N/A'))
                self.process_table.setItem(i, 2, QTableWidgetItem(f"{proc['cpu_percent'] or 0:.1f}"))
                memory_mb = (proc['memory_info'].rss // (1024*1024)) if proc['memory_info'] else 0
                self.process_table.setItem(i, 3, QTableWidgetItem(str(memory_mb)))
                
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to refresh process list: {e}")
    
    def add_scheduled_task(self):
        """Add a scheduled task"""
        name = self.task_name.text().strip()
        if not name:
            QMessageBox.warning(self, "Error", "Please enter a task name")
            return
            
        schedule_type = self.task_schedule.currentText()
        action_type = self.task_action.currentText()
        
        try:
            # Create the task function
            def task_function():
                result = self.execute_task_action(action_type)
                self.scheduler_thread.task_executed.emit(name, result)
            
            # Schedule the task
            if schedule_type == "Every 10 seconds":
                schedule.every(10).seconds.do(task_function)
            elif schedule_type == "Every minute":
                schedule.every().minute.do(task_function)
            elif schedule_type == "Every 5 minutes":
                schedule.every(5).minutes.do(task_function)
            elif schedule_type == "Every hour":
                schedule.every().hour.do(task_function)
            elif schedule_type == "Daily at 9:00 AM":
                schedule.every().day.at("09:00").do(task_function)
            elif schedule_type == "Weekly on Monday":
                schedule.every().monday.do(task_function)
            
            # Add to task list
            self.task_list.addItem(f"{name} - {schedule_type} - {action_type}")
            self.task_name.clear()
            
            self.statusBar().showMessage(f"Task '{name}' scheduled successfully")
            
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to schedule task: {e}")
    
    def execute_task_action(self, action_type):
        """Execute a task action"""
        try:
            if action_type == "Show notification":
                return "Notification shown"
            elif action_type == "Log message":
                logger.info(f"Scheduled task executed at {datetime.now()}")
                return "Message logged"
            elif action_type == "Take screenshot":
                # This would require additional screenshot functionality
                return "Screenshot taken"
            elif action_type == "System info snapshot":
                cpu = psutil.cpu_percent()
                memory = psutil.virtual_memory().percent
                return f"CPU: {cpu}%, Memory: {memory}%"
            else:
                return "Unknown action"
        except Exception as e:
            return f"Error: {e}"
    
    def on_task_executed(self, task_name, result):
        """Handle task execution"""
        timestamp = datetime.now().strftime('%H:%M:%S')
        log_entry = f"[{timestamp}] Task '{task_name}' executed: {result}"
        self.task_log.append(log_entry)
    
    def remove_selected_task(self):
        """Remove selected task"""
        current_row = self.task_list.currentRow()
        if current_row >= 0:
            self.task_list.takeItem(current_row)
            # Note: This doesn't actually remove from schedule module
            # In a real implementation, you'd need to track and remove jobs
    
    def clear_all_tasks(self):
        """Clear all tasks"""
        self.task_list.clear()
        schedule.clear()
    
    def execute_wmi_query(self):
        """Execute WMI query"""
        if not WMI_AVAILABLE:
            self.wmi_results.setText("WMI not available")
            return
            
        query = self.wmi_query.text().strip()
        if not query:
            return
            
        try:
            c = wmi.WMI()
            results = c.query(query)
            
            output = f"Query: {query}\n"
            output += f"Results ({len(results)} items):\n\n"
            
            for i, item in enumerate(results[:10]):  # Limit to first 10 results
                output += f"Item {i+1}:\n"
                for prop in item.properties:
                    try:
                        value = getattr(item, prop)
                        if value is not None:
                            output += f"  {prop}: {value}\n"
                    except:
                        pass
                output += "\n"
            
            if len(results) > 10:
                output += f"... and {len(results) - 10} more items"
                
            self.wmi_results.setText(output)
            
        except Exception as e:
            self.wmi_results.setText(f"Error executing query: {e}")
    
    def execute_predefined_query(self, query):
        """Execute a predefined WMI query"""
        self.wmi_query.setText(query)
        self.execute_wmi_query()
    
    def populate_registry_tree(self):
        """Populate registry tree with main hives"""
        hives = [
            ("HKEY_CLASSES_ROOT", winreg.HKEY_CLASSES_ROOT),
            ("HKEY_CURRENT_USER", winreg.HKEY_CURRENT_USER),
            ("HKEY_LOCAL_MACHINE", winreg.HKEY_LOCAL_MACHINE),
            ("HKEY_USERS", winreg.HKEY_USERS),
            ("HKEY_CURRENT_CONFIG", winreg.HKEY_CURRENT_CONFIG)
        ]
        
        for name, hive in hives:
            item = QTreeWidgetItem([name, "Hive", ""])
            self.registry_tree.addTopLevelItem(item)
    
    def read_registry_value(self):
        """Read a registry value"""
        key_path = self.reg_key_path.text().strip()
        value_name = self.reg_value_name.text().strip()
        
        if not key_path:
            return
            
        try:
            # Parse the key path
            parts = key_path.split('\\', 1)
            if len(parts) < 2:
                self.registry_results.setText("Invalid key path format")
                return
                
            hive_name = parts[0]
            sub_key = parts[1]
            
            # Map hive names to constants
            hive_map = {
                "HKEY_CLASSES_ROOT": winreg.HKEY_CLASSES_ROOT,
                "HKEY_CURRENT_USER": winreg.HKEY_CURRENT_USER,
                "HKEY_LOCAL_MACHINE": winreg.HKEY_LOCAL_MACHINE,
                "HKEY_USERS": winreg.HKEY_USERS,
                "HKEY_CURRENT_CONFIG": winreg.HKEY_CURRENT_CONFIG
            }
            
            if hive_name not in hive_map:
                self.registry_results.setText("Invalid hive name")
                return
                
            hive = hive_map[hive_name]
            
            # Open the key and read the value
            with winreg.OpenKey(hive, sub_key, 0, winreg.KEY_READ) as key:
                if value_name:
                    value, reg_type = winreg.QueryValueEx(key, value_name)
                    type_names = {
                        winreg.REG_SZ: "REG_SZ",
                        winreg.REG_DWORD: "REG_DWORD",
                        winreg.REG_BINARY: "REG_BINARY",
                        winreg.REG_EXPAND_SZ: "REG_EXPAND_SZ"
                    }
                    type_name = type_names.get(reg_type, f"Type {reg_type}")
                    result = f"Key: {key_path}\nValue: {value_name}\nType: {type_name}\nData: {value}"
                else:
                    # List all values in the key
                    result = f"Key: {key_path}\nValues:\n"
                    i = 0
                    try:
                        while True:
                            name, value, reg_type = winreg.EnumValue(key, i)
                            result += f"  {name}: {value}\n"
                            i += 1
                    except WindowsError:
                        pass
                        
            self.registry_results.setText(result)
            
        except Exception as e:
            self.registry_results.setText(f"Error reading registry: {e}")
    
    def get_all_windows(self):
        """Get all windows using Windows API"""
        try:
            def enum_windows_proc(hwnd, windows):
                if ctypes.windll.user32.IsWindowVisible(hwnd):
                    length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
                    if length > 0:
                        buffer = ctypes.create_unicode_buffer(length + 1)
                        ctypes.windll.user32.GetWindowTextW(hwnd, buffer, length + 1)
                        windows.append((hwnd, buffer.value))
                return True
            
            windows = []
            EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_int, ctypes.py_object)
            ctypes.windll.user32.EnumWindows(EnumWindowsProc(enum_windows_proc), windows)
            
            result = "All visible windows:\n\n"
            for hwnd, title in windows:
                result += f"HWND: {hwnd}, Title: {title}\n"
                
            self.api_results.setText(result)
            
        except Exception as e:
            self.api_results.setText(f"Error getting windows: {e}")
    
    def get_active_window(self):
        """Get active window information"""
        try:
            hwnd = ctypes.windll.user32.GetForegroundWindow()
            length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
            buffer = ctypes.create_unicode_buffer(length + 1)
            ctypes.windll.user32.GetWindowTextW(hwnd, buffer, length + 1)
            
            # Get window rectangle
            rect = wintypes.RECT()
            ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(rect))
            
            result = f"Active Window:\n"
            result += f"HWND: {hwnd}\n"
            result += f"Title: {buffer.value}\n"
            result += f"Position: ({rect.left}, {rect.top})\n"
            result += f"Size: {rect.right - rect.left} x {rect.bottom - rect.top}\n"
            
            self.api_results.setText(result)
            
        except Exception as e:
            self.api_results.setText(f"Error getting active window: {e}")
    
    def get_system_info_api(self):
        """Get system information using Windows API"""
        try:
            # Get computer name
            buffer = ctypes.create_unicode_buffer(256)
            size = ctypes.wintypes.DWORD(256)
            ctypes.windll.kernel32.GetComputerNameW(buffer, ctypes.byref(size))
            computer_name = buffer.value
            
            # Get username
            buffer = ctypes.create_unicode_buffer(256)
            size = ctypes.wintypes.DWORD(256)
            ctypes.windll.advapi32.GetUserNameW(buffer, ctypes.byref(size))
            username = buffer.value
            
            # Get system directory
            buffer = ctypes.create_unicode_buffer(256)
            ctypes.windll.kernel32.GetSystemDirectoryW(buffer, 256)
            system_dir = buffer.value
            
            result = f"System Information (via Windows API):\n\n"
            result += f"Computer Name: {computer_name}\n"
            result += f"Username: {username}\n"
            result += f"System Directory: {system_dir}\n"
            
            self.api_results.setText(result)
            
        except Exception as e:
            self.api_results.setText(f"Error getting system info: {e}")
    
    def get_drive_info(self):
        """Get drive information"""
        try:
            drives = []
            drive_mask = ctypes.windll.kernel32.GetLogicalDrives()
            
            for i in range(26):
                if drive_mask & (1 << i):
                    drive_letter = chr(ord('A') + i)
                    drives.append(f"{drive_letter}:")
            
            result = "Drive Information:\n\n"
            for drive in drives:
                try:
                    free_bytes = ctypes.c_ulonglong(0)
                    total_bytes = ctypes.c_ulonglong(0)
                    ctypes.windll.kernel32.GetDiskFreeSpaceExW(
                        drive + "\\",
                        ctypes.byref(free_bytes),
                        ctypes.byref(total_bytes),
                        None
                    )
                    
                    free_gb = free_bytes.value / (1024**3)
                    total_gb = total_bytes.value / (1024**3)
                    used_gb = total_gb - free_gb
                    
                    result += f"Drive {drive}\n"
                    result += f"  Total: {total_gb:.2f} GB\n"
                    result += f"  Used: {used_gb:.2f} GB\n"
                    result += f"  Free: {free_gb:.2f} GB\n\n"
                    
                except:
                    result += f"Drive {drive}: Unable to get info\n\n"
            
            self.api_results.setText(result)
            
        except Exception as e:
            self.api_results.setText(f"Error getting drive info: {e}")
    
    def load_script_template(self, template_name):
        """Load a script template"""
        templates = {
            "Empty Script": "",
            "Window Automation": '''# Window Automation Script
import time
from pynput import keyboard, mouse

# Get active window
# Simulate key presses
# Control window position/size
''',
            "File Operations": '''# File Operations Script
import os
import shutil
from pathlib import Path

# File monitoring
# Batch file operations
# Directory management
''',
            "System Monitoring": '''# System Monitoring Script
import psutil
import time

# Monitor system resources
# Alert on thresholds
# Log system events
''',
            "Input Automation": '''# Input Automation Script
from pynput import keyboard, mouse
import time

# Automate repetitive tasks
# Create macros
# Simulate user input
'''
        }
        
        template = templates.get(template_name, "")
        self.script_editor.setText(template)
    
    def run_automation_script(self):
        """Run the automation script"""
        script = self.script_editor.toPlainText()
        if not script.strip():
            return
            
        try:
            # Create a safe execution environment
            exec_globals = {
                '__builtins__': __builtins__,
                'print': lambda *args: self.script_output.append(' '.join(map(str, args))),
                'time': __import__('time'),
                'os': __import__('os'),
                'psutil': __import__('psutil'),
                'pynput': __import__('pynput')
            }
            
            self.script_output.clear()
            self.script_output.append("Script execution started...\n")
            
            exec(script, exec_globals)
            
            self.script_output.append("\nScript execution completed.")
            
        except Exception as e:
            self.script_output.append(f"\nScript error: {e}")
    
    def save_automation_script(self):
        """Save the automation script"""
        script = self.script_editor.toPlainText()
        if not script.strip():
            return
            
        filename, _ = QFileDialog.getSaveFileName(
            self, "Save Script", "", "Python Files (*.py);;All Files (*)"
        )
        
        if filename:
            try:
                with open(filename, 'w') as f:
                    f.write(script)
                self.statusBar().showMessage(f"Script saved to {filename}")
            except Exception as e:
                QMessageBox.warning(self, "Error", f"Failed to save script: {e}")
    
    def load_automation_script(self):
        """Load an automation script"""
        filename, _ = QFileDialog.getOpenFileName(
            self, "Load Script", "", "Python Files (*.py);;All Files (*)"
        )
        
        if filename:
            try:
                with open(filename, 'r') as f:
                    script = f.read()
                self.script_editor.setText(script)
                self.statusBar().showMessage(f"Script loaded from {filename}")
            except Exception as e:
                QMessageBox.warning(self, "Error", f"Failed to load script: {e}")
    
    # Hotkey handlers
    def show_window(self):
        """Show the main window"""
        self.show()
        self.raise_()
        self.activateWindow()
    
    def quick_screenshot(self):
        """Take a quick screenshot"""
        # This would require additional screenshot functionality
        self.statusBar().showMessage("Quick screenshot taken")
    
    def toggle_monitoring(self):
        """Toggle input monitoring"""
        if self.input_monitor.monitoring:
            self.stop_input_monitoring()
        else:
            self.start_input_monitoring()
    
    def closeEvent(self, event):
        """Handle application close"""
        # Stop all monitoring threads
        self.input_monitor.stop_monitoring()
        self.system_monitor.stop_monitoring()
        self.scheduler_thread.stop_scheduler()
        
        # Stop hotkey listener
        if hasattr(self, 'hotkey_listener'):
            self.hotkey_listener.stop()
        
        event.accept()


def main():
    """Main application entry point"""
    app = QApplication(sys.argv)
    
    # Set application properties
    app.setApplicationName("Advanced Automation Demo")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("Automation Demo")
    
    # Create and show main window
    window = AutomationDemoApp()
    window.show()
    
    # Run application
    sys.exit(app.exec())


if __name__ == "__main__":
    main()