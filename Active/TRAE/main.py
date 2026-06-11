import sys
import asyncio
import subprocess
import json
from datetime import datetime
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, 
    QWidget, QTextEdit, QLineEdit, QPushButton, QLabel,
    QScrollArea, QFrame, QSplitter, QTabWidget
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer, QProcess
from PyQt6.QtGui import QFont, QPalette, QColor
from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIModel
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import os
from dotenv import load_dotenv
from agent_creator import AgentCreator, AgentTemplate
from agent_creator_ui import AgentCreatorWidget
from calendar_functions import schedule_meetings, create_events, manage_appointments

# Load environment variables
load_dotenv()

class ChatMessage(BaseModel):
    role: str  # 'user' or 'assistant'
    content: str
    timestamp: datetime

class ConversationMemory:
    def __init__(self, max_messages: int = 50):
        self.messages: List[ChatMessage] = []
        self.max_messages = max_messages
    
    def add_message(self, role: str, content: str):
        message = ChatMessage(role=role, content=content, timestamp=datetime.now())
        self.messages.append(message)
        
        # Keep only the last max_messages
        if len(self.messages) > self.max_messages:
            self.messages = self.messages[-self.max_messages:]
    
    def get_context(self) -> str:
        """Get conversation context for the AI"""
        if not self.messages:
            return "No previous conversation."
        
        context = "Previous conversation:\n"
        for msg in self.messages[-10:]:  # Last 10 messages for context
            context += f"{msg.role}: {msg.content}\n"
        return context
    
    def clear(self):
        self.messages.clear()

class TerminalExecutor:
    def __init__(self):
        self.command_history: List[Dict[str, Any]] = []
        self.retry_patterns = {
            # Common retry scenarios
            'permission_denied': ['permission denied', 'access denied', 'access is denied'],
            'file_not_found': ['no such file', 'cannot find', 'file not found', 'path not found'],
            'network_error': ['network unreachable', 'connection refused', 'timeout', 'dns resolution failed'],
            'package_error': ['package not found', 'could not find', 'no matching distribution'],
            'syntax_error': ['syntax error', 'invalid syntax', 'unexpected token'],
            'module_error': ['modulenotfounderror', 'no module named', 'import error']
        }
        
        self.retry_solutions = {
            'permission_denied': ['runas /user:Administrator "{command}"', 'powershell -Command "Start-Process cmd -ArgumentList \"/c {command}\" -Verb RunAs"'],
            'file_not_found': ['dir /s "{filename}"', 'where {filename}'],
            'network_error': ['ping google.com', 'ipconfig /flushdns'],
            'package_error': ['pip list', 'pip install --upgrade pip', 'python -m pip install {package}'],
            'module_error': ['pip list | findstr {module}', 'pip install {module}', 'python -c "import sys; print(sys.path)"']
        }
    
    def execute_command(self, command: str, max_retries: int = 2, context_info: str = "") -> Dict[str, Any]:
        """Execute a command with intelligent retry mechanism"""
        original_command = command
        retry_count = 0
        
        while retry_count <= max_retries:
            try:
                # Execute the command
                result = subprocess.run(
                    command,
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=30  # 30 second timeout
                )
                
                execution_result = {
                    "command": command,
                    "original_command": original_command,
                    "timestamp": datetime.now().isoformat(),
                    "return_code": result.returncode,
                    "stdout": result.stdout,
                    "stderr": result.stderr,
                    "success": result.returncode == 0,
                    "retry_count": retry_count,
                    "context_info": context_info
                }
                
                self.command_history.append(execution_result)
                
                # If successful or max retries reached, return result
                if result.returncode == 0 or retry_count >= max_retries:
                    return execution_result
                
                # Analyze error and attempt intelligent retry
                retry_command = self._analyze_error_and_suggest_retry(command, result.stderr, result.stdout)
                if retry_command and retry_command != command:
                    command = retry_command
                    retry_count += 1
                    continue
                else:
                    return execution_result
                    
            except subprocess.TimeoutExpired:
                error_result = {
                    "command": command,
                    "original_command": original_command,
                    "timestamp": datetime.now().isoformat(),
                    "return_code": -1,
                    "stdout": "",
                    "stderr": "Command timed out after 30 seconds",
                    "success": False,
                    "retry_count": retry_count,
                    "context_info": context_info
                }
                self.command_history.append(error_result)
                return error_result
                
            except Exception as e:
                error_result = {
                    "command": command,
                    "original_command": original_command,
                    "timestamp": datetime.now().isoformat(),
                    "return_code": -1,
                    "stdout": "",
                    "stderr": str(e),
                    "success": False,
                    "retry_count": retry_count,
                    "context_info": context_info
                }
                self.command_history.append(error_result)
                return error_result
    
    def _analyze_error_and_suggest_retry(self, command: str, stderr: str, stdout: str) -> str:
        """Analyze error output and suggest intelligent retry command"""
        error_text = (stderr + " " + stdout).lower()
        
        # Check for known error patterns
        for error_type, patterns in self.retry_patterns.items():
            if any(pattern in error_text for pattern in patterns):
                solutions = self.retry_solutions.get(error_type, [])
                if solutions:
                    # Try to extract relevant info from command for smart substitution
                    if error_type == 'package_error':
                        # Extract package name from pip install commands
                        if 'pip install' in command:
                            package = command.split('pip install')[-1].strip()
                            return solutions[0].format(package=package)
                    elif error_type == 'module_error':
                        # Extract module name from import errors
                        if 'no module named' in error_text:
                            import re
                            match = re.search(r"no module named '([^']+)'", error_text)
                            if match:
                                module = match.group(1)
                                return f"pip install {module}"
                    elif error_type == 'file_not_found':
                        # Try to find the file
                        words = command.split()
                        for word in words:
                            if '.' in word or '\\' in word or '/' in word:
                                return f"dir /s *{word}*"
                    
                    # Return first solution with command substitution
                    return solutions[0].format(command=command)
        
        return None
    
    def get_recent_output(self, last_n: int = 3) -> str:
        """Get recent command outputs for context in subsequent commands"""
        if not self.command_history:
            return "No previous command history."
        
        recent_commands = self.command_history[-last_n:]
        context = "Recent command history:\n"
        
        for i, cmd in enumerate(recent_commands, 1):
            context += f"{i}. Command: {cmd['command']}\n"
            if cmd['success']:
                context += f"   Output: {cmd['stdout'][:200]}{'...' if len(cmd['stdout']) > 200 else ''}\n"
            else:
                context += f"   Error: {cmd['stderr'][:200]}{'...' if len(cmd['stderr']) > 200 else ''}\n"
            context += "\n"
        
        return context
    
    def get_history(self) -> List[Dict[str, Any]]:
        return self.command_history.copy()
    
    def clear_history(self):
        self.command_history.clear()

class ChatWorker(QThread):
    message_received = pyqtSignal(str)
    error_occurred = pyqtSignal(str)
    command_executed = pyqtSignal(dict)
    
    def __init__(self, agent, message, memory, terminal_executor):
        super().__init__()
        self.agent = agent
        self.message = message
        self.memory = memory
        self.terminal_executor = terminal_executor
    
    def run(self):
        try:
            # Add user message to memory
            self.memory.add_message("user", self.message)
            
            # Create context with memory and terminal capabilities
            context = self.memory.get_context()
            
            # Get recent terminal output for context
            recent_terminal_output = self.terminal_executor.get_recent_output(5)
            terminal_context = ""
            if recent_terminal_output:
                terminal_context = f"\n\nRECENT TERMINAL OUTPUT (for context):\n{recent_terminal_output}\n"
            
            # Get command history for better decision making
            if hasattr(self.terminal_executor, 'command_history') and self.terminal_executor.command_history:
                # Handle both string and dict formats in command history
                recent_commands = []
                for cmd in self.terminal_executor.command_history[-5:]:
                    if isinstance(cmd, dict):
                        recent_commands.append(f"- {cmd.get('command', str(cmd))}")
                    else:
                        recent_commands.append(f"- {cmd}")
                command_history = "\n".join(recent_commands)
                history_context = f"\n\nRECENT COMMANDS EXECUTED:\n{command_history}\n" if command_history else ""
            else:
                history_context = ""
            
            # Enhanced prompt with memory and terminal access
            enhanced_message = f"""
Context: {context}

User message: {self.message}

IMPORTANT: You have access to execute terminal/command prompt commands. You can execute:
1. Single commands
2. Sequential commands (multiple steps)

For SINGLE commands, use this format:
COMMAND: <the_actual_command>

For SEQUENTIAL commands (multiple steps), use this format:
SEQUENCE:
1. COMMAND: <first_command>
2. COMMAND: <second_command>
3. COMMAND: <third_command>

SMART RETRY FEATURES:
- The system automatically retries failed commands with intelligent error analysis
- Common issues like missing directories, permission errors, and typos are handled
- You can reference recent terminal output and command history for better decisions
- Use the context below to make informed choices about next steps

Examples:
- Single: "list files" → COMMAND: dir
- Sequential: "create a folder and list contents" → 
  SEQUENCE:
  1. COMMAND: mkdir test_folder
  2. COMMAND: dir

When users ask for multi-step tasks, plan the steps and use SEQUENCE format.
For regular conversation, respond normally without COMMAND or SEQUENCE.
{terminal_context}{history_context}
"""
            
            # Run the async function in the thread
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            response = loop.run_until_complete(self.agent.run(enhanced_message))
            
            # Check if response contains commands (single or sequential)
            response_text = response.output.strip()
            
            # Check for SEQUENCE: format (multiple commands)
            if "SEQUENCE:" in response_text:
                self.execute_command_sequence(response_text)
            # Check for single COMMAND: format
            elif "COMMAND:" in response_text:
                self.execute_single_command(response_text)
            # Check for CALENDAR: format (calendar functions)
            elif "CALENDAR:" in response_text:
                self.execute_calendar_function(response_text)
            else:
                # Regular response - also check if user is asking for terminal commands
                user_msg_lower = self.message.lower()
                terminal_keywords = ['run', 'execute', 'command', 'terminal', 'cmd', 'list files', 'dir', 'ls', 'install', 'pip', 'python', 'version', 'check']
                command_found = False
                
                if any(keyword in user_msg_lower for keyword in terminal_keywords) and not command_found:
                    # AI didn't provide a command but user seems to want one
                    response_text += "\n\n(Note: If you wanted me to execute a terminal command, please be more specific about what command to run)"
                
                self.memory.add_message("assistant", response_text)
                self.message_received.emit(response_text)
            
            loop.close()
        except Exception as e:
            self.error_occurred.emit(str(e))
    
    def execute_single_command(self, response_text):
        """Execute a single command from the response with enhanced context"""
        # Find the COMMAND: pattern and extract everything after it
        command_start = response_text.find("COMMAND:")
        if command_start != -1:
            # Get everything after COMMAND:
            command_part = response_text[command_start + 8:].strip()  # 8 = len("COMMAND:")
            
            # Take only the first line as the command (in case there's more text after)
            command_lines = command_part.split('\n')
            if command_lines and command_lines[0].strip():
                command = command_lines[0].strip()
                
                # Get recent context for smarter execution
                context_info = self.terminal_executor.get_recent_output(3)
                
                # Execute the command with retry mechanism
                result = self.terminal_executor.execute_command(command, max_retries=2, context_info=context_info)
                self.command_executed.emit(result)
                
                # Create enhanced follow-up response about the command execution
                if result["success"]:
                    follow_up = f"✅ Successfully executed: {result['command']}"
                    if result['retry_count'] > 0:
                        follow_up += f" (after {result['retry_count']} retries)"
                    follow_up += f"\n\n📋 Output:\n{result['stdout']}"
                    if result['stderr']:
                        follow_up += f"\n\n⚠️ Warnings:\n{result['stderr']}"
                else:
                    follow_up = f"❌ Command failed: {result['command']}"
                    if result['retry_count'] > 0:
                        follow_up += f" (tried {result['retry_count']} retries)"
                    follow_up += f"\n\n🚫 Error:\n{result['stderr']}"
                    
                    # Suggest potential solutions based on error analysis
                    if 'original_command' in result and result['original_command'] != result['command']:
                        follow_up += f"\n\n🔄 Attempted retry with: {result['command']}"
                
                self.memory.add_message("assistant", follow_up)
                self.message_received.emit(follow_up)
    
    def execute_calendar_function(self, response_text):
        """Execute a calendar function from the response"""
        # Find the CALENDAR: pattern and extract everything after it
        calendar_start = response_text.find("CALENDAR:")
        if calendar_start != -1:
            # Get everything after CALENDAR:
            function_part = response_text[calendar_start + 9:].strip()  # 9 = len("CALENDAR:")
            
            # Take only the first line as the function call (in case there's more text after)
            function_lines = function_part.split('\n')
            if function_lines and function_lines[0].strip():
                function_call = function_lines[0].strip()
                
                try:
                    # Import calendar functions
                    from calendar_functions import schedule_meetings, create_events, manage_appointments
                    
                    # Execute the function call safely
                    # This is a simple eval for the specific calendar functions
                    if function_call.startswith('schedule_meetings('):
                        result = eval(function_call, {"schedule_meetings": schedule_meetings})
                    elif function_call.startswith('create_events('):
                        result = eval(function_call, {"create_events": create_events})
                    elif function_call.startswith('manage_appointments('):
                        result = eval(function_call, {"manage_appointments": manage_appointments})
                    else:
                        result = '{"success": false, "message": "Unknown calendar function"}'
                    
                    # Create response about the calendar operation
                    follow_up = f"📅 Calendar Function Executed: {function_call}\n\n📋 Result:\n{result}"
                    
                    self.memory.add_message("assistant", follow_up)
                    self.message_received.emit(follow_up)
                    
                except Exception as e:
                    error_msg = f"❌ Calendar function failed: {function_call}\n\n🚫 Error: {str(e)}"
                    self.memory.add_message("assistant", error_msg)
                    self.message_received.emit(error_msg)
    
    def execute_command_sequence(self, response_text):
        """Execute a sequence of commands with enhanced context and retry"""
        import time
        import re
        
        # Find all commands in the sequence
        # Look for patterns like "1. COMMAND: xxx", "2. COMMAND: yyy", etc.
        command_pattern = r'\d+\.\s*COMMAND:\s*(.+?)(?=\n|$)'
        commands = re.findall(command_pattern, response_text, re.MULTILINE)
        
        if not commands:
            # Fallback: look for any COMMAND: lines in the sequence
            lines = response_text.split('\n')
            commands = []
            for line in lines:
                if 'COMMAND:' in line:
                    cmd_start = line.find('COMMAND:') + 8
                    cmd = line[cmd_start:].strip()
                    if cmd:
                        commands.append(cmd)
        
        if commands:
            all_results = []
            follow_up = f"📋 Executing {len(commands)} commands in sequence:\n\n"
            
            for i, command in enumerate(commands, 1):
                # Get recent context for smarter execution
                context_info = self.terminal_executor.get_recent_output(3)
                
                # Execute the command with retry mechanism
                result = self.terminal_executor.execute_command(command, max_retries=2, context_info=context_info)
                self.command_executed.emit(result)
                all_results.append(result)
                
                # Add result to follow-up
                retry_info = f" (after {result['retry_count']} retries)" if result['retry_count'] > 0 else ""
                follow_up += f"Step {i}: {result['command']}{retry_info}\n"
                
                if result["success"]:
                    follow_up += f"✅ Success: {result['stdout'][:100]}{'...' if len(result['stdout']) > 100 else ''}\n"
                else:
                    follow_up += f"❌ Failed: {result['stderr'][:100]}{'...' if len(result['stderr']) > 100 else ''}\n"
                    # Show retry attempt if different command was tried
                    if 'original_command' in result and result['original_command'] != result['command']:
                        follow_up += f"   🔄 Retry attempted: {result['command']}\n"
                follow_up += "\n"
                
                # Add delay between commands (except after the last one)
                if i < len(commands):
                    time.sleep(0.5)  # 0.5 second delay
            
            # Summary
            successful = sum(1 for r in all_results if r['success'])
            follow_up += f"Sequence completed: {successful}/{len(commands)} commands successful."
            
            if all(r["success"] for r in all_results):
                follow_up += "\n\n✅ All commands completed successfully!"
                # Add context about what was accomplished
                recent_output = self.terminal_executor.get_recent_output(5)
                if recent_output:
                    follow_up += f"\n\n📊 Recent terminal context available for next steps."
            else:
                follow_up += "\n\n❌ Some commands failed."
                follow_up += "\n💡 The agent can use this error information for smarter retry strategies."
            
            self.memory.add_message("assistant", follow_up)
            self.message_received.emit(follow_up)

class ChatBubble(QFrame):
    def __init__(self, message: str, is_user: bool = False):
        super().__init__()
        self.setFrameStyle(QFrame.Shape.Box)
        self.setLineWidth(1)
        
        layout = QVBoxLayout()
        
        # Message text
        text_label = QLabel(message)
        text_label.setWordWrap(True)
        text_label.setFont(QFont("Arial", 10))
        
        # Style based on sender
        if is_user:
            self.setStyleSheet("""
                QFrame {
                    background-color: #007ACC;
                    color: white;
                    border-radius: 10px;
                    margin: 5px;
                    padding: 10px;
                }
            """)
            text_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        else:
            self.setStyleSheet("""
                QFrame {
                    background-color: #F0F0F0;
                    color: black;
                    border-radius: 10px;
                    margin: 5px;
                    padding: 10px;
                }
            """)
            text_label.setAlignment(Qt.AlignmentFlag.AlignLeft)
        
        layout.addWidget(text_label)
        self.setLayout(layout)

class TerminalWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        # Terminal output area
        self.terminal_output = QTextEdit()
        self.terminal_output.setReadOnly(True)
        self.terminal_output.setFont(QFont("Consolas", 10))
        self.terminal_output.setStyleSheet("""
            QTextEdit {
                background-color: #1e1e1e;
                color: #ffffff;
                border: 1px solid #333333;
                border-radius: 5px;
                padding: 10px;
            }
        """)
        
        # Command input area
        input_layout = QHBoxLayout()
        
        self.command_input = QLineEdit()
        self.command_input.setPlaceholderText("Enter command to execute...")
        self.command_input.setFont(QFont("Consolas", 10))
        self.command_input.setStyleSheet("""
            QLineEdit {
                background-color: #2d2d2d;
                color: #ffffff;
                border: 1px solid #555555;
                border-radius: 3px;
                padding: 5px;
            }
        """)
        
        self.execute_button = QPushButton("Execute")
        self.execute_button.setStyleSheet("""
            QPushButton {
                background-color: #007ACC;
                color: white;
                border: none;
                border-radius: 3px;
                padding: 5px 15px;
            }
            QPushButton:hover {
                background-color: #005A9E;
            }
        """)
        
        self.clear_button = QPushButton("Clear")
        self.clear_button.setStyleSheet("""
            QPushButton {
                background-color: #666666;
                color: white;
                border: none;
                border-radius: 3px;
                padding: 5px 15px;
            }
            QPushButton:hover {
                background-color: #555555;
            }
        """)
        
        input_layout.addWidget(QLabel("$"))
        input_layout.addWidget(self.command_input)
        input_layout.addWidget(self.execute_button)
        input_layout.addWidget(self.clear_button)
        
        layout.addWidget(self.terminal_output)
        layout.addLayout(input_layout)
        
        self.setLayout(layout)
        
        # Connect signals
        self.clear_button.clicked.connect(self.clear_terminal)
    
    def add_command_result(self, result: Dict[str, Any]):
        """Add command execution result to terminal"""
        timestamp = datetime.fromisoformat(result['timestamp']).strftime('%H:%M:%S')
        
        # Add command
        self.terminal_output.append(f"<span style='color: #00ff00;'>[{timestamp}] $ {result['command']}</span>")
        
        # Add output
        if result['stdout']:
            self.terminal_output.append(f"<span style='color: #ffffff;'>{result['stdout']}</span>")
        
        # Add errors
        if result['stderr']:
            self.terminal_output.append(f"<span style='color: #ff6b6b;'>Error: {result['stderr']}</span>")
        
        # Add return code
        color = "#00ff00" if result['success'] else "#ff6b6b"
        self.terminal_output.append(f"<span style='color: {color};'>Exit code: {result['return_code']}</span>")
        self.terminal_output.append("")
        
        # Scroll to bottom
        cursor = self.terminal_output.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self.terminal_output.setTextCursor(cursor)
    
    def clear_terminal(self):
        """Clear terminal output"""
        self.terminal_output.clear()
    
    def get_command_input(self) -> str:
        """Get current command input"""
        return self.command_input.text().strip()
    
    def clear_command_input(self):
        """Clear command input"""
        self.command_input.clear()

class ChatWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Pydantic AI Chat Assistant with Dynamic Agents")
        self.setGeometry(100, 100, 1400, 900)
        
        # Initialize agent as None first
        self.agent = None
        
        # Initialize memory and terminal executor
        self.memory = ConversationMemory()
        self.terminal_executor = TerminalExecutor()
        self.agent_creator = AgentCreator()
        self.current_agent_name = "Default Agent"
        
        # Set up the UI first
        self.init_ui()
        
        # Then initialize the AI agent
        self.init_agent()
        
        # Chat history (deprecated, using memory now)
        self.chat_history = []
        
    def init_agent(self):
        """Initialize the pydantic AI agent"""
        try:
            # Get OpenAI API key from environment
            api_key = os.getenv('OPENAI_API_KEY')
            if not api_key:
                # Add error message to chat if UI is ready
                if hasattr(self, 'chat_layout'):
                    self.add_message("Error: Please set your OPENAI_API_KEY environment variable in the .env file", is_user=False)
                self.agent = None
                return
            
            # Create the model with provider
            from pydantic_ai.providers.openai import OpenAIProvider
            provider = OpenAIProvider(api_key=api_key)
            model = OpenAIModel('gpt-4o', provider=provider)
            
            # Create the agent with enhanced capabilities
            system_prompt = """
You are an advanced AI assistant with access to conversation memory, terminal execution, and GUI automation capabilities through pyautogui.

ENHANCED FEATURES:
🔄 SMART RETRY MECHANISM: Commands automatically retry with intelligent error analysis
📊 CONTEXT AWARENESS: Access to recent terminal output and command history for better decisions
🧠 ADAPTIVE LEARNING: Use previous command results to inform next steps

IMPORTANT COMMAND EXECUTION RULES:
1. When users ask you to run, execute, check, install, list, or perform any system-level task, you MUST respond with:
COMMAND: <actual_command>

2. For GUI automation tasks (clicking, typing, hotkeys), use:
COMMAND: python -c "import pyautogui; <pyautogui_code>"

3. For complex multi-step tasks involving both terminal and GUI, use:
SEQUENCE:
1. COMMAND: <terminal_command>
2. COMMAND: python -c "import pyautogui; <gui_automation>"
3. COMMAND: <additional_commands>

4. SMART RETRY CAPABILITIES:
- Automatic retry for common errors (missing directories, typos, permissions)
- Context-aware command suggestions based on recent terminal output
- Intelligent error pattern recognition and solution application
- Use recent command history to avoid repeating failed approaches

5. PYAUTOGUI CAPABILITIES:
- pyautogui.click(x, y) - Click at coordinates
- pyautogui.write('text') - Type text
- pyautogui.press('key') - Press single key (enter, tab, esc, etc.)
- pyautogui.hotkey('ctrl', 'c') - Press key combinations
- pyautogui.scroll(clicks) - Scroll mouse wheel
- pyautogui.screenshot() - Take screenshot
- pyautogui.locateOnScreen('image.png') - Find image on screen
- pyautogui.sleep(seconds) - Add delays

6. COMMON GUI AUTOMATION EXAMPLES:
- Open app and type: 
  SEQUENCE:
  1. COMMAND: start notepad
  2. COMMAND: python -c "import pyautogui; pyautogui.sleep(1); pyautogui.write('Hello World')"

- Use hotkeys:
  COMMAND: python -c "import pyautogui; pyautogui.hotkey('ctrl', 'a'); pyautogui.hotkey('ctrl', 'c')"

- Click and type:
  COMMAND: python -c "import pyautogui; pyautogui.click(500, 300); pyautogui.write('text')"

7. SAFETY FEATURES:
- ALWAYS add pyautogui.sleep(1) at the start of any pyautogui command
- Add pyautogui.sleep() delays between actions
- Use pyautogui.FAILSAFE = True for safety (move mouse to corner to stop)
- For precise clicking, consider taking screenshot first

8. CONTEXT UTILIZATION:
- Reference recent terminal output when making decisions
- Learn from previous command failures to suggest better alternatives
- Use command history to understand the current workflow state
- Adapt strategies based on what has already been attempted

9. Do NOT explain first - execute immediately by responding with the COMMAND: or SEQUENCE: format

10. Examples of when to use commands:
- "list files" → COMMAND: dir
- "open notepad and type hello" → SEQUENCE with start notepad + pyautogui.write
- "press ctrl+c" → COMMAND: python -c "import pyautogui; pyautogui.hotkey('ctrl', 'c')"
- "click at 100,200" → COMMAND: python -c "import pyautogui; pyautogui.click(100, 200)"

11. For regular conversation (questions, explanations, discussions), respond normally without COMMAND:

12. You can remember previous conversations and refer back to them

13. CALENDAR FUNCTIONS (for Calendar agents):
If you are a Calendar agent, you have access to these Python functions:
- schedule_meetings(title, date, time, duration=60, attendees=[], description="")
- create_events(title, date, time=None, duration=60, event_type="event", description="")
- manage_appointments(action, appointment_id=None, **kwargs)

For calendar operations, use:
CALENDAR: <function_call>

Examples:
- "Schedule a meeting tomorrow at 2pm" → CALENDAR: schedule_meetings("Team Meeting", "2024-01-15", "14:00")
- "Create an event for my birthday" → CALENDAR: create_events("Birthday", "2024-01-20")
- "List all appointments" → CALENDAR: manage_appointments("list")
- "Delete appointment 5" → CALENDAR: manage_appointments("delete", 5)

Be direct and execute commands when requested. The user expects immediate action for system and GUI tasks.
Leverage the smart retry system and context awareness to provide more reliable and intelligent automation.
"""
            
            self.agent = Agent(
                model,
                system_prompt=system_prompt
            )
            
            # Add success message if UI is ready
            if hasattr(self, 'chat_layout'):
                self.add_message("AI agent initialized successfully! You can start chatting.", is_user=False)
            
        except Exception as e:
            # Add error message to chat if UI is ready
            if hasattr(self, 'chat_layout'):
                self.add_message(f"Error: Failed to initialize AI agent: {str(e)}", is_user=False)
            self.agent = None
    
    def init_ui(self):
        """Initialize the user interface"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QVBoxLayout()
        
        # Title with current agent indicator
        title_container = QWidget()
        title_layout = QVBoxLayout()
        
        title_label = QLabel("Pydantic AI Chat Assistant with Dynamic Agents")
        title_label.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet("color: #007ACC; margin: 5px;")
        title_layout.addWidget(title_label)
        
        self.current_agent_label = QLabel(f"Current Agent: {self.current_agent_name}")
        self.current_agent_label.setFont(QFont("Arial", 10))
        self.current_agent_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.current_agent_label.setStyleSheet("color: #666666; margin: 2px;")
        title_layout.addWidget(self.current_agent_label)
        
        title_container.setLayout(title_layout)
        main_layout.addWidget(title_container)
        
        # Create main tab widget
        self.main_tab_widget = QTabWidget()
        
        # Chat and Terminal Tab
        chat_terminal_tab = QWidget()
        chat_terminal_layout = QVBoxLayout()
        
        # Create side-by-side layout with splitter for chat and terminal
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setStyleSheet("""
            QSplitter::handle {
                background-color: #CCCCCC;
                width: 3px;
            }
            QSplitter::handle:hover {
                background-color: #007ACC;
            }
        """)
        
        # Chat section with title
        chat_container = QWidget()
        chat_container_layout = QVBoxLayout()
        chat_title = QLabel("Chat")
        chat_title.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        chat_title.setStyleSheet("color: #007ACC; margin: 5px; padding: 5px;")
        chat_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        chat_container_layout.addWidget(chat_title)
        
        # Chat tab content
        self.chat_tab = QWidget()
        self.init_chat_tab()
        chat_container_layout.addWidget(self.chat_tab)
        chat_container.setLayout(chat_container_layout)
        
        # Terminal section with title
        terminal_container = QWidget()
        terminal_container_layout = QVBoxLayout()
        terminal_title = QLabel("Terminal")
        terminal_title.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        terminal_title.setStyleSheet("color: #007ACC; margin: 5px; padding: 5px;")
        terminal_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        terminal_container_layout.addWidget(terminal_title)
        
        # Terminal widget
        self.terminal_widget = TerminalWidget()
        terminal_container_layout.addWidget(self.terminal_widget)
        terminal_container.setLayout(terminal_container_layout)
        
        # Add both containers to splitter
        splitter.addWidget(chat_container)
        splitter.addWidget(terminal_container)
        
        # Set equal sizes for both panels
        splitter.setSizes([500, 400])
        
        chat_terminal_layout.addWidget(splitter)
        chat_terminal_tab.setLayout(chat_terminal_layout)
        
        # Add chat/terminal tab
        self.main_tab_widget.addTab(chat_terminal_tab, "💬 Chat & Terminal")
        
        # Agent Creator Tab
        self.agent_creator_widget = AgentCreatorWidget(self.agent_creator)
        self.agent_creator_widget.agent_selected.connect(self.switch_to_agent)
        self.agent_creator_widget.agent_created.connect(self.on_agent_created)
        self.main_tab_widget.addTab(self.agent_creator_widget, "🤖 Agent Creator")
        
        main_layout.addWidget(self.main_tab_widget)
        
        # Status label
        self.status_label = QLabel("Ready to chat!")
        self.status_label.setFont(QFont("Arial", 9))
        self.status_label.setStyleSheet("color: #666666; margin: 5px;")
        main_layout.addWidget(self.status_label)
        
        central_widget.setLayout(main_layout)
        
        # Connect terminal signals
        self.terminal_widget.execute_button.clicked.connect(self.execute_terminal_command)
        self.terminal_widget.command_input.returnPressed.connect(self.execute_terminal_command)
    
    def init_chat_tab(self):
        """Initialize the chat tab"""
        layout = QVBoxLayout()
        
        # Chat area
        self.chat_scroll = QScrollArea()
        self.chat_widget = QWidget()
        self.chat_layout = QVBoxLayout(self.chat_widget)
        self.chat_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        
        self.chat_scroll.setWidget(self.chat_widget)
        self.chat_scroll.setWidgetResizable(True)
        self.chat_scroll.setStyleSheet("""
            QScrollArea {
                border: 1px solid #CCCCCC;
                border-radius: 5px;
                background-color: white;
            }
        """)
        
        layout.addWidget(self.chat_scroll)
        
        # Input area
        input_layout = QHBoxLayout()
        
        self.message_input = QLineEdit()
        self.message_input.setPlaceholderText("Type your message here...")
        self.message_input.setFont(QFont("Arial", 10))
        self.message_input.setStyleSheet("""
            QLineEdit {
                border: 2px solid #CCCCCC;
                border-radius: 5px;
                padding: 8px;
                font-size: 12px;
            }
            QLineEdit:focus {
                border-color: #007ACC;
            }
        """)
        self.message_input.returnPressed.connect(self.send_message)
        
        self.send_button = QPushButton("Send")
        self.send_button.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        self.send_button.setStyleSheet("""
            QPushButton {
                background-color: #007ACC;
                color: white;
                border: none;
                border-radius: 5px;
                padding: 8px 16px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #005A9E;
            }
            QPushButton:pressed {
                background-color: #004080;
            }
        """)
        self.send_button.clicked.connect(self.send_message)
        
        input_layout.addWidget(self.message_input)
        input_layout.addWidget(self.send_button)
        
        layout.addLayout(input_layout)
        
        self.chat_tab.setLayout(layout)
    
    def add_message(self, message: str, is_user: bool = False):
        """Add a message bubble to the chat"""
        bubble = ChatBubble(message, is_user)
        self.chat_layout.addWidget(bubble)
        
        # Scroll to bottom
        QTimer.singleShot(100, self.scroll_to_bottom)
    
    def scroll_to_bottom(self):
        """Scroll chat area to bottom"""
        scrollbar = self.chat_scroll.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
    
    def send_message(self):
        """Send a message to the AI agent"""
        message = self.message_input.text().strip()
        if not message:
            return
        
        if not self.agent:
            self.show_error("AI agent not initialized. Please check your OpenAI API key.")
            return
        
        # Clear input
        self.message_input.clear()
        
        # Add user message to chat
        self.add_message(message, is_user=True)
        
        # Update status
        self.status_label.setText("AI is thinking...")
        self.send_button.setEnabled(False)
        
        # Send to AI agent in background thread with memory and terminal
        self.worker = ChatWorker(self.agent, message, self.memory, self.terminal_executor)
        self.worker.message_received.connect(self.on_ai_response)
        self.worker.error_occurred.connect(self.on_ai_error)
        self.worker.command_executed.connect(self.on_command_executed)
        self.worker.start()
    
    def execute_terminal_command(self):
        """Execute a command directly from the terminal tab"""
        command = self.terminal_widget.get_command_input()
        if not command:
            return
        
        # Clear input
        self.terminal_widget.clear_command_input()
        
        # Execute command
        result = self.terminal_executor.execute_command(command)
        
        # Display result in terminal
        self.terminal_widget.add_command_result(result)
        
        # Update status
        if result['success']:
            self.status_label.setText(f"Command executed successfully: {command}")
        else:
            self.status_label.setText(f"Command failed: {command}")
    
    def on_ai_response(self, response: str):
        """Handle AI response"""
        self.add_message(response, is_user=False)
        self.status_label.setText("Ready to chat!")
        self.send_button.setEnabled(True)
        self.message_input.setFocus()
    
    def on_command_executed(self, result: Dict[str, Any]):
        """Handle command executed by AI agent"""
        # Display command result in terminal panel
        self.terminal_widget.add_command_result(result)
        
        # Update status
        if result['success']:
            self.status_label.setText(f"AI executed command: {result['command']}")
        else:
            self.status_label.setText(f"AI command failed: {result['command']}")
    
    def on_ai_error(self, error: str):
        """Handle AI error"""
        self.show_error(f"AI Error: {error}")
        self.status_label.setText("Error occurred. Please try again.")
        self.send_button.setEnabled(True)
        self.message_input.setFocus()
    
    def show_error(self, message: str):
        """Show error message in chat"""
        self.add_message(f"Error: {message}", is_user=False)
    
    def switch_to_agent(self, agent_name: str):
        """Switch to a different agent"""
        try:
            # Get API key
            api_key = os.getenv('OPENAI_API_KEY')
            if not api_key:
                self.add_message("Error: Please set your OPENAI_API_KEY environment variable", is_user=False)
                return
            
            # Create agent from template
            agent = self.agent_creator.create_agent_from_template(agent_name, api_key)
            if agent:
                self.agent = agent
                self.current_agent_name = agent_name
                self.setWindowTitle(f"Pydantic AI Chat Assistant - {agent_name}")
                self.add_message(f"Switched to agent: {agent_name}", is_user=False)
            else:
                self.add_message(f"Failed to switch to agent: {agent_name}", is_user=False)
        except Exception as e:
            self.add_message(f"Error switching to agent {agent_name}: {str(e)}", is_user=False)
    
    def on_agent_created(self, agent_name: str):
        """Handle when a new agent is created"""
        self.add_message(f"New agent '{agent_name}' has been created and is available for use.", is_user=False)

def main():
    app = QApplication(sys.argv)
    
    # Set application style
    app.setStyle('Fusion')
    
    # Create and show the main window
    window = ChatWindow()
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()