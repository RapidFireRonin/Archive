"""Main window for the Visual Scheduler application."""

from datetime import datetime, date
from typing import Optional

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
    QTextEdit, QPushButton, QLabel, QMessageBox, QStatusBar,
    QMenuBar, QMenu, QToolBar, QLineEdit, QFrame
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt6.QtGui import QAction, QFont, QIcon

from visual_scheduler.gui.calendar_widget import CalendarWidget
from visual_scheduler.gui.event_list_widget import EventListWidget
from visual_scheduler.ai.agent import CalendarAgent, AgentResponse
from visual_scheduler.scheduler.backend import SchedulerBackend
from visual_scheduler.models.events import Event
from visual_scheduler.speech.speech_manager import SpeechManager


class AIProcessingThread(QThread):
    """Thread for processing AI commands without blocking the UI."""
    
    response_ready = pyqtSignal(object)  # AgentResponse
    
    def __init__(self, agent: CalendarAgent, command: str, events: list):
        super().__init__()
        self.agent = agent
        self.command = command
        self.events = events
    
    def run(self):
        """Process the AI command."""
        try:
            response = self.agent.process_command(self.command, self.events)
            self.response_ready.emit(response)
        except Exception as e:
            error_response = AgentResponse(
                action="ERROR",
                success=False,
                message=f"Error processing command: {str(e)}"
            )
            self.response_ready.emit(error_response)


class MainWindow(QMainWindow):
    """Main application window."""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Visual Scheduler - AI-Powered Calendar")
        self.setGeometry(100, 100, 1200, 800)
        
        # Initialize backend components
        self.scheduler = SchedulerBackend()
        self.ai_agent = CalendarAgent()
        self.speech_manager = SpeechManager()
        
        # UI components
        self.calendar_widget = None
        self.event_list_widget = None
        self.ai_input = None
        self.ai_output = None
        self.status_bar = None
        self.voice_input_button = None
        self.voice_output_button = None
        
        # Threading
        self.ai_thread = None
        
        # Speech state
        self.is_listening = False
        
        self.setup_ui()
        self.setup_connections()
        self.refresh_calendar()
    
    def setup_ui(self):
        """Set up the user interface."""
        # Create central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Create main layout
        main_layout = QHBoxLayout(central_widget)
        
        # Create splitter for resizable panels
        splitter = QSplitter(Qt.Orientation.Horizontal)
        main_layout.addWidget(splitter)
        
        # Left panel - Calendar and events
        left_panel = self.create_left_panel()
        splitter.addWidget(left_panel)
        
        # Right panel - AI interface
        right_panel = self.create_right_panel()
        splitter.addWidget(right_panel)
        
        # Set splitter proportions
        splitter.setSizes([800, 400])
        
        # Create menu bar
        self.create_menu_bar()
        
        # Create toolbar
        self.create_toolbar()
        
        # Create status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready - Enter AI commands to manage your calendar")
    
    def create_left_panel(self) -> QWidget:
        """Create the left panel with calendar and event list."""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # Calendar widget
        self.calendar_widget = CalendarWidget()
        layout.addWidget(self.calendar_widget)
        
        # Event list widget
        self.event_list_widget = EventListWidget()
        layout.addWidget(self.event_list_widget)
        
        return panel
    
    def create_right_panel(self) -> QWidget:
        """Create the right panel with AI interface."""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # AI Interface title
        title_label = QLabel("AI Calendar Assistant")
        title_label.setFont(QFont("Arial", 14, QFont.Weight.Bold))
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title_label)
        
        # AI output area
        output_label = QLabel("AI Response:")
        layout.addWidget(output_label)
        
        self.ai_output = QTextEdit()
        self.ai_output.setReadOnly(True)
        self.ai_output.setMaximumHeight(200)
        self.ai_output.setPlaceholderText("AI responses will appear here...")
        layout.addWidget(self.ai_output)
        
        # AI input area
        input_label = QLabel("Enter your command:")
        layout.addWidget(input_label)
        
        # Input field and buttons
        input_layout = QHBoxLayout()
        
        self.ai_input = QLineEdit()
        self.ai_input.setPlaceholderText("e.g., 'Schedule a meeting tomorrow at 2 PM' or 'Show me all events next week'")
        input_layout.addWidget(self.ai_input)
        
        # Voice input button
        self.voice_input_button = QPushButton("🎤")
        self.voice_input_button.setMinimumWidth(40)
        self.voice_input_button.setMaximumWidth(40)
        self.voice_input_button.setToolTip("Click to speak your command")
        input_layout.addWidget(self.voice_input_button)
        
        self.send_button = QPushButton("Send")
        self.send_button.setMinimumWidth(80)
        input_layout.addWidget(self.send_button)
        
        layout.addLayout(input_layout)
        
        # Voice output controls
        voice_layout = QHBoxLayout()
        
        self.voice_output_button = QPushButton("🔊 Speak Response")
        self.voice_output_button.setToolTip("Click to hear the AI response")
        voice_layout.addWidget(self.voice_output_button)
        
        # Voice settings info
        voice_info = QLabel("Voice: Kokoro TTS (requires server at localhost:8880)")
        voice_info.setStyleSheet("color: gray; font-size: 10px;")
        voice_layout.addWidget(voice_info)
        
        layout.addLayout(voice_layout)
        
        # Examples section
        examples_frame = QFrame()
        examples_frame.setFrameStyle(QFrame.Shape.Box)
        examples_layout = QVBoxLayout(examples_frame)
        
        examples_title = QLabel("Example Commands:")
        examples_title.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        examples_layout.addWidget(examples_title)
        
        examples = [
            "• Schedule a dentist appointment next Tuesday at 10 AM",
            "• Create a weekly team meeting every Monday at 9 AM",
            "• Show me all events for this week",
            "• Delete the meeting on Friday",
            "• Move tomorrow's lunch to 1 PM",
            "• Find all high priority events"
        ]
        
        for example in examples:
            example_label = QLabel(example)
            example_label.setWordWrap(True)
            examples_layout.addWidget(example_label)
        
        layout.addWidget(examples_frame)
        
        # Add stretch to push everything to the top
        layout.addStretch()
        
        return panel
    
    def create_menu_bar(self):
        """Create the application menu bar."""
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu('File')
        
        refresh_action = QAction('Refresh Calendar', self)
        refresh_action.triggered.connect(self.refresh_calendar)
        file_menu.addAction(refresh_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction('Exit', self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # View menu
        view_menu = menubar.addMenu('View')
        
        today_action = QAction('Go to Today', self)
        today_action.triggered.connect(self.go_to_today)
        view_menu.addAction(today_action)
        
        # AI menu
        ai_menu = menubar.addMenu('AI')
        
        clear_memory_action = QAction('Clear Conversation Memory', self)
        clear_memory_action.triggered.connect(self.clear_ai_memory)
        ai_menu.addAction(clear_memory_action)
        
        show_summary_action = QAction('Show Conversation Summary', self)
        show_summary_action.triggered.connect(self.show_conversation_summary)
        ai_menu.addAction(show_summary_action)
        
        # Help menu
        help_menu = menubar.addMenu('Help')
        
        about_action = QAction('About', self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
    
    def create_toolbar(self):
        """Create the application toolbar."""
        toolbar = QToolBar()
        self.addToolBar(toolbar)
        
        # Today button
        today_action = QAction('Today', self)
        today_action.triggered.connect(self.go_to_today)
        toolbar.addAction(today_action)
        
        toolbar.addSeparator()
        
        # Refresh button
        refresh_action = QAction('Refresh', self)
        refresh_action.triggered.connect(self.refresh_calendar)
        toolbar.addAction(refresh_action)
    
    def setup_connections(self):
        """Set up signal-slot connections."""
        # AI input connections
        self.send_button.clicked.connect(self.process_ai_command)
        self.ai_input.returnPressed.connect(self.process_ai_command)
        
        # Speech input/output connections
        self.voice_input_button.clicked.connect(self.toggle_voice_input)
        self.voice_output_button.clicked.connect(self.speak_ai_response)
        
        # Speech manager signal connections
        self.speech_manager.speech_recognized.connect(self.on_speech_recognized)
        self.speech_manager.error_occurred.connect(self.on_speech_error)
        self.speech_manager.listening_started.connect(self.on_listening_started)
        self.speech_manager.listening_stopped.connect(self.on_listening_stopped)
        self.speech_manager.speech_completed.connect(self.on_speech_completed)
        
        # Calendar connections
        if self.calendar_widget:
            self.calendar_widget.date_selected.connect(self.on_date_selected)
        
        # Event list connections
        if self.event_list_widget:
            self.event_list_widget.event_selected.connect(self.on_event_selected)
    
    def process_ai_command(self):
        """Process the AI command from the input field."""
        command = self.ai_input.text().strip()
        if not command:
            return
        
        # Clear input and show processing
        self.ai_input.clear()
        self.ai_output.setText("Processing command...")
        self.send_button.setEnabled(False)
        self.status_bar.showMessage("Processing AI command...")
        
        # Get current events for context and update AI agent's memory
        current_events = self.scheduler.get_all_events()
        self.ai_agent.update_events_cache(current_events)
        
        # Start AI processing in background thread
        self.ai_thread = AIProcessingThread(self.ai_agent, command, current_events)
        self.ai_thread.response_ready.connect(self.handle_ai_response)
        self.ai_thread.start()
    
    def handle_ai_response(self, response: AgentResponse):
        """Handle the AI response."""
        self.send_button.setEnabled(True)
        
        if response.success:
            self.ai_output.setText(f"✅ {response.message}")
            
            # Process the action
            if response.action == "CREATE_EVENT" and response.events:
                for event in response.events:
                    event_id = self.scheduler.create_event(event)
                    self.ai_output.append(f"\nCreated event: {event.title} (ID: {event_id})")
            
            elif response.action == "QUERY_EVENTS" and response.data:
                from visual_scheduler.models.events import EventQuery
                query = EventQuery(**response.data)
                events = self.scheduler.query_events(query)
                
                if events:
                    self.ai_output.append(f"\nFound {len(events)} events:")
                    for event in events[:10]:  # Limit display
                        self.ai_output.append(f"• {event.title} - {event.start_date}")
                else:
                    self.ai_output.append("\nNo events found matching your criteria.")
            
            elif response.action == "UPDATE_EVENT" and response.data:
                # Handle event updates
                event_id = response.data.get('event_id')
                updates = response.data.get('updates', {})
                
                if event_id and updates:
                    success = self.scheduler.update_event(event_id, updates)
                    if success:
                        self.ai_output.append(f"\nUpdated event successfully.")
                    else:
                        self.ai_output.append(f"\nFailed to update event. Event not found.")
                else:
                    # Try to find event by title or other criteria
                    search_criteria = response.data.get('search_criteria', {})
                    if search_criteria:
                        # Find matching events
                        from visual_scheduler.models.events import EventQuery
                        query = EventQuery(**search_criteria)
                        matching_events = self.scheduler.query_events(query)
                        
                        if len(matching_events) == 1:
                            event = matching_events[0]
                            success = self.scheduler.update_event(event.id, updates)
                            if success:
                                self.ai_output.append(f"\nUpdated event '{event.title}' successfully.")
                            else:
                                self.ai_output.append(f"\nFailed to update event.")
                        elif len(matching_events) > 1:
                            self.ai_output.append(f"\nFound {len(matching_events)} matching events. Please be more specific.")
                        else:
                            self.ai_output.append(f"\nNo matching events found to update.")
            
            elif response.action == "DELETE_EVENT" and response.data:
                # Handle event deletion
                event_id = response.data.get('event_id')
                
                if event_id:
                    success = self.scheduler.delete_event(event_id)
                    if success:
                        self.ai_output.append(f"\nDeleted event successfully.")
                    else:
                        self.ai_output.append(f"\nFailed to delete event. Event not found.")
                else:
                    # Try to find event by title or other criteria
                    search_criteria = response.data.get('search_criteria', {})
                    if search_criteria or search_criteria == {}:  # Handle empty dict for "delete all"
                        # Find matching events
                        from visual_scheduler.models.events import EventQuery
                        
                        # Handle "delete all" case with empty search criteria
                        if search_criteria == {}:
                            matching_events = self.scheduler.get_all_events()
                        else:
                            query = EventQuery(**search_criteria)
                            matching_events = self.scheduler.query_events(query)
                        
                        if len(matching_events) == 1:
                            event = matching_events[0]
                            success = self.scheduler.delete_event(event.id)
                            if success:
                                self.ai_output.append(f"\nDeleted event '{event.title}' successfully.")
                            else:
                                self.ai_output.append(f"\nFailed to delete event.")
                        elif len(matching_events) > 1:
                            # Delete all matching events
                            deleted_count = 0
                            total_count = len(matching_events)
                            for event in matching_events:
                                if self.scheduler.delete_event(event.id):
                                    deleted_count += 1
                            
                            if deleted_count == total_count:
                                self.ai_output.append(f"\nSuccessfully deleted all {deleted_count} matching events.")
                            else:
                                self.ai_output.append(f"\nDeleted {deleted_count} out of {total_count} matching events.")
                        else:
                            self.ai_output.append(f"\nNo matching events found to delete.")
                    else:
                        self.ai_output.append(f"\nNo event ID or search criteria provided for deletion.")
            
            elif response.action == "LIST_EVENTS" and response.data:
                from visual_scheduler.models.events import EventQuery
                query = EventQuery(**response.data)
                events = self.scheduler.query_events(query)
                
                if events:
                    self.ai_output.append(f"\nListing {len(events)} events:")
                    for event in events:
                        time_str = f" at {event.start_time}" if event.start_time else " (all day)"
                        self.ai_output.append(f"• {event.title} - {event.start_date}{time_str}")
                else:
                    self.ai_output.append("\nNo events found for the specified period.")
            
            elif response.action == "MULTIPLE_ACTIONS":
                # Handle multiple actions
                if response.events:
                    # Create all events
                    for event in response.events:
                        event_id = self.scheduler.create_event(event)
                        self.ai_output.append(f"\nCreated event: {event.title} (ID: {event_id})")
                
                if response.data and 'action_details' in response.data:
                    # Process other actions
                    for action_detail in response.data['action_details']:
                        action_type = action_detail.get('action')
                        
                        if action_type == 'UPDATE_EVENT':
                            # Handle update actions
                            params = action_detail.get('parameters', {})
                            event_id = params.get('event_id')
                            updates = params.get('updates', {})
                            
                            if event_id and updates:
                                success = self.scheduler.update_event(event_id, updates)
                                if success:
                                    self.ai_output.append(f"\nUpdated event successfully.")
                        
                        elif action_type == 'DELETE_EVENT':
                            # Handle delete actions
                            params = action_detail.get('parameters', {})
                            event_id = params.get('event_id')
                            
                            if event_id:
                                success = self.scheduler.delete_event(event_id)
                                if success:
                                    self.ai_output.append(f"\nDeleted event successfully.")
                                else:
                                    self.ai_output.append(f"\nFailed to delete event with ID {event_id}.")
                            else:
                                # Try to find event by search criteria
                                search_criteria = params.get('search_criteria', {})
                                if search_criteria:
                                    from visual_scheduler.models.events import EventQuery
                                    query = EventQuery(**search_criteria)
                                    matching_events = self.scheduler.query_events(query)
                                    
                                    if len(matching_events) == 1:
                                        event = matching_events[0]
                                        success = self.scheduler.delete_event(event.id)
                                        if success:
                                            self.ai_output.append(f"\nDeleted event '{event.title}' successfully.")
                                        else:
                                            self.ai_output.append(f"\nFailed to delete event '{event.title}'.")
                                    elif len(matching_events) > 1:
                                        # Delete all matching events
                                        deleted_count = 0
                                        for event in matching_events:
                                            if self.scheduler.delete_event(event.id):
                                                deleted_count += 1
                                        self.ai_output.append(f"\nDeleted {deleted_count} out of {len(matching_events)} matching events.")
                                    else:
                                        self.ai_output.append(f"\nNo matching events found to delete.")
                                else:
                                    self.ai_output.append(f"\nNo event ID or search criteria provided for deletion.")
                
                # Show summary
                if response.data:
                    completed = response.data.get('actions_completed', 0)
                    total = response.data.get('total_actions', 0)
                    self.ai_output.append(f"\n✅ Completed {completed}/{total} actions successfully.")
            
            elif response.action == "CONVERSATION":
                # Pure conversational response - message is already displayed
                pass
            
            # Refresh the calendar display
            self.refresh_calendar()
            self.status_bar.showMessage("Command processed successfully")
        
        else:
            self.ai_output.setText(f"❌ {response.message}")
            self.status_bar.showMessage("Error processing command")
        
        # Clean up thread
        if self.ai_thread:
            self.ai_thread.deleteLater()
            self.ai_thread = None
    
    def refresh_calendar(self):
        """Refresh the calendar display with current events."""
        if self.calendar_widget:
            # Get events for the current month
            current_date = self.calendar_widget.get_selected_date()
            start_date = current_date.replace(day=1)
            
            # Get last day of month
            if current_date.month == 12:
                end_date = current_date.replace(year=current_date.year + 1, month=1, day=1)
            else:
                end_date = current_date.replace(month=current_date.month + 1, day=1)
            
            events = self.scheduler.get_events_for_date_range(start_date, end_date)
            self.calendar_widget.update_events(events)
        
        # Update AI agent's event cache with all events for context awareness
        all_events = self.scheduler.get_all_events()
        self.ai_agent.update_events_cache(all_events)
        
        # Update event list for selected date
        self.update_event_list()
    
    def update_event_list(self):
        """Update the event list for the selected date."""
        if self.calendar_widget and self.event_list_widget:
            selected_date = self.calendar_widget.get_selected_date()
            events = self.scheduler.get_events_for_date(selected_date)
            self.event_list_widget.update_events(events)
    
    def on_date_selected(self, selected_date: date):
        """Handle date selection in calendar."""
        self.update_event_list()
        self.status_bar.showMessage(f"Selected: {selected_date.strftime('%B %d, %Y')}")
    
    def on_event_selected(self, event: Event):
        """Handle event selection in event list."""
        if event:
            self.status_bar.showMessage(f"Selected event: {event.title}")
    
    def go_to_today(self):
        """Navigate calendar to today's date."""
        if self.calendar_widget:
            self.calendar_widget.go_to_today()
            self.refresh_calendar()
    
    def clear_ai_memory(self):
        """Clear AI conversation memory."""
        self.ai_agent.clear_conversation_history()
        self.ai_output.setText("🧠 AI conversation memory cleared.")
        self.status_bar.showMessage("AI memory cleared")
    
    def show_conversation_summary(self):
        """Show recent conversation summary."""
        summary = self.ai_agent.get_conversation_summary()
        self.ai_output.setText(f"📝 Conversation Summary:\n\n{summary}")
    
    def show_about(self):
        """Show about dialog."""
        QMessageBox.about(
            self,
            "About Visual Scheduler",
            "Visual Scheduler v0.1.0\n\n"
            "An AI-powered calendar and scheduling application.\n\n"
            "Features:\n"
            "• Natural language event creation\n"
            "• Visual calendar interface\n"
            "• Recurring events support\n"
            "• Smart event management\n"
            "• AI conversation memory\n"
            "• Full event context awareness\n\n"
            "Powered by GPT-4o and PyQt6"
        )
    
    # Speech-related methods
    def toggle_voice_input(self):
        """Toggle voice input listening."""
        if self.is_listening:
            self.stop_voice_input()
        else:
            self.start_voice_input()
    
    def start_voice_input(self):
        """Start listening for voice input."""
        if not self.speech_manager.is_speech_recognition_available():
            QMessageBox.warning(
                self,
                "Speech Recognition Unavailable",
                "Speech recognition is not available.\n\n"
                "Please install the required packages:\n"
                "• speechrecognition\n"
                "• pyaudio\n\n"
                "Run: pip install speechrecognition pyaudio"
            )
            return
        
        self.speech_manager.start_listening(timeout=10, phrase_time_limit=15)
    
    def stop_voice_input(self):
        """Stop listening for voice input."""
        self.speech_manager.stop_listening()
    
    def speak_ai_response(self):
        """Speak the current AI response using text-to-speech."""
        response_text = self.ai_output.toPlainText()
        
        if not response_text.strip():
            self.status_bar.showMessage("No response to speak")
            return
        
        # Remove emoji and formatting for better TTS
        clean_text = response_text.replace("✅", "").replace("❌", "").replace("📝", "")
        clean_text = clean_text.strip()
        
        if not self.speech_manager.is_tts_available():
            QMessageBox.warning(
                self,
                "Text-to-Speech Unavailable",
                "Kokoro-FastAPI server is not available.\n\n"
                "Please ensure the Kokoro-FastAPI server is running at:\n"
                "http://localhost:8880\n\n"
                "Follow the setup instructions to start the server."
            )
            return
        
        self.speech_manager.speak_text(clean_text)
        self.status_bar.showMessage("Speaking response...")
    
    def on_speech_recognized(self, text: str):
        """Handle recognized speech input."""
        self.ai_input.setText(text)
        self.status_bar.showMessage(f"Speech recognized: {text}")
        
        # Automatically process the command
        self.process_ai_command()
    
    def on_speech_error(self, error: str):
        """Handle speech recognition errors."""
        self.status_bar.showMessage(f"Speech error: {error}")
        
        # Show detailed error for important issues
        if "timeout" not in error.lower():
            QMessageBox.warning(self, "Speech Recognition Error", error)
    
    def on_listening_started(self):
        """Handle listening started event."""
        self.is_listening = True
        self.voice_input_button.setText("🔴")
        self.voice_input_button.setToolTip("Click to stop listening")
        self.status_bar.showMessage("Listening for speech... Speak your command now.")
    
    def on_listening_stopped(self):
        """Handle listening stopped event."""
        self.is_listening = False
        self.voice_input_button.setText("🎤")
        self.voice_input_button.setToolTip("Click to speak your command")
        self.status_bar.showMessage("Stopped listening")
    
    def on_speech_completed(self):
        """Handle speech playback completion."""
        self.status_bar.showMessage("Speech playback completed")
    
    def closeEvent(self, event):
        """Handle application close event."""
        # Clean up speech resources
        if hasattr(self, 'speech_manager'):
            self.speech_manager.cleanup()
        
        # Clean up any running threads
        if self.ai_thread and self.ai_thread.isRunning():
            self.ai_thread.terminate()
            self.ai_thread.wait()
        
        event.accept()