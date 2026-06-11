import os
import sys
from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QTextEdit, QLineEdit, QPushButton, QLabel, QMessageBox
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QTextCursor

from langchain_openai import ChatOpenAI
from langchain.agents import AgentExecutor, create_react_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.memory import ConversationBufferMemory
from langchain.tools import Tool

import openpyxl
from openpyxl import Workbook
from datetime import datetime

import docx

# --- Configuration ---
DESKTOP_PATH = os.path.join(os.path.expanduser("~"), "Desktop")
EXCEL_FILE_NAME = "automation_sheet.xlsx"
EXCEL_FILE_PATH = os.path.join(DESKTOP_PATH, EXCEL_FILE_NAME)

SYSTEM_PROMPT_DOCX_FILE = "system prompt.docx"
SYSTEM_PROMPT_DOCX_PATH = os.path.join(DESKTOP_PATH, SYSTEM_PROMPT_DOCX_FILE)
# --- End Configuration ---


# --- System Prompt Loading Function ---
def load_system_prompt_from_docx(file_path: str) -> str:
    """
    Loads the system prompt from a .docx file.
    Returns the extracted text plus ReAct instructions (or defaults on error).
    """
    default_base_instruction = "You are a helpful AI assistant."
    react_format_instruction = (
    "You have access to the following tools:\n\n{tools}\n\n"
    "Use the following format:\n\n"
    "Question: the input question you must answer\n"
    "Thought: you should always think about what to do\n"
    "Action: the action to take, should be one of [{tool_names}]\n"
    "Action Input: the input to the action\n"
    "Observation: the result of the action\n"
    "... (this Thought/Action/Action Input/Observation can repeat N times)\n"
    "Thought: I now know the final answer\n"
    "Final Answer: the final answer to the original input question\n\n"
    "Important:\n"
    "- Call a tool at most once for the same input.\n"
    "- If a tool returns success, immediately stop calling tools.\n"
    "- After success, write the Final Answer without repeating tool usage.\n"
    "- Tool outputs may be terse; do not re-run the same tool to verify.\n"
    "Begin!"


    )

    try:
        document = docx.Document(file_path)
        full_text = "\n".join(p.text for p in document.paragraphs).strip()
        base = full_text if full_text else default_base_instruction
        if not full_text:
            print(f"Warning: '{file_path}' is empty. Using default base system prompt.")
        else:
            print(f"Loaded custom system prompt from '{file_path}'.")
    except Exception as e:
        print(f"Error loading system prompt from '{file_path}': {e}. Using default base system prompt.")
        base = default_base_instruction

    return f"{base}\n\n{react_format_instruction}"


# --- LangChain Agent Worker Thread ---
class AgentWorker(QThread):
    """Worker thread to run the LangChain agent without blocking the GUI."""
    response_signal = pyqtSignal(str)
    error_signal = pyqtSignal(str)

    def __init__(self, agent_executor: AgentExecutor, user_input: str):
        super().__init__()
        self.agent_executor = agent_executor
        self.user_input = user_input

    def run(self):
        try:
            # Note: AgentExecutor handles memory, so only pass 'input'
            response = self.agent_executor.invoke({"input": self.user_input})
            self.response_signal.emit(response["output"])
        except Exception as e:
            self.error_signal.emit(f"An error occurred: {e}")


# --- Excel Helpers ---
def get_or_create_excel_sheet():
    """Ensures the Excel file exists and returns the workbook."""
    if not os.path.exists(EXCEL_FILE_PATH):
        wb = Workbook()
        ws = wb.active
        ws.title = "AutomationData"
        ws.append(["Timestamp", "Data1", "Data2", "Data3"])
        wb.save(EXCEL_FILE_PATH)
        print(f"Created new Excel file: {EXCEL_FILE_PATH}")
    else:
        wb = openpyxl.load_workbook(EXCEL_FILE_PATH)
    return wb


def add_excel_row(data_string: str) -> str:
    """
    Adds a new row to 'automation_sheet.xlsx' on the Desktop.
    Expects a comma-separated string (e.g., "value1,value2,value3").
    A timestamp is automatically added as the first column.
    """
    try:
        wb = get_or_create_excel_sheet()
        ws = wb.active
        data_values = [item.strip() for item in data_string.split(",")] if data_string else []
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ws.append([timestamp] + data_values)
        wb.save(EXCEL_FILE_PATH)

        # ✅ Return something that makes the agent stop
        return "✅ Excel row added successfully. Proceed directly to Final Answer."
    except Exception as e:
        return f"ERROR: {e}"



# --- Define Tools ---
def create_agent_tools():
    """Creates and returns the list of tools for the LangChain agent."""

    def get_current_time_tool_func(_: str) -> str:
        # Keep output terse; agent will format final response.
        return datetime.now().strftime("%H:%M:%S")

    tools = [
        Tool(
            name="Get Current Time",
            func=get_current_time_tool_func,
            description="Get the current local time as HH:MM:SS. Input is ignored."
        ),
        Tool(
            name="Add Excel Row",
            func=add_excel_row,
            description=(
                "Add a row to 'automation_sheet.xlsx' on the Desktop. "
                "Input: a comma-separated string of values (no timestamp). "
                "A timestamp is automatically added as the first column. "
                "Returns 'OK' on success."
            )
        )
    ]
    return tools


# --- GUI Application ---
class ChatApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("LangChain Agent with Excel Tool (gpt-4.1-mini)")
        self.setGeometry(100, 100, 800, 600)

        self.init_ui()
        self.init_agent()

    def init_ui(self):
        main_layout = QVBoxLayout()
        self.setLayout(main_layout)

        self.chat_display = QTextEdit()
        self.chat_display.setReadOnly(True)
        self.chat_display.setStyleSheet("font-size: 14px; padding: 10px;")
        main_layout.addWidget(self.chat_display)

        input_layout = QHBoxLayout()
        self.user_input = QLineEdit()
        self.user_input.setPlaceholderText("Type your message here...")
        self.user_input.returnPressed.connect(self.send_message)
        self.user_input.setStyleSheet("font-size: 14px; padding: 5px;")
        input_layout.addWidget(self.user_input)

        self.send_button = QPushButton("Send")
        self.send_button.clicked.connect(self.send_message)
        self.send_button.setStyleSheet("font-size: 14px; padding: 5px;")
        input_layout.addWidget(self.send_button)

        main_layout.addLayout(input_layout)

        self.status_label = QLabel("Ready")
        self.status_label.setStyleSheet("font-size: 12px; color: gray; margin-top: 5px;")
        main_layout.addWidget(self.status_label)

    def init_agent(self):
        # Check for API key
        if "OPENAI_API_KEY" not in os.environ:
            QMessageBox.critical(self, "API Key Error", "OPENAI_API_KEY environment variable not set. Please set it before running.")
            sys.exit(1)

        # Load system prompt (custom + ReAct instructions)
        self.system_prompt_content = load_system_prompt_from_docx(SYSTEM_PROMPT_DOCX_PATH)
        self.display_message(f"Agent: Initializing with system prompt from '{SYSTEM_PROMPT_DOCX_FILE}'...", "System")

        # LLM (switched to gpt-4.1-mini)
        self.llm = ChatOpenAI(temperature=0, model="gpt-4.1-mini")

        # Tools & memory
        self.tools = create_agent_tools()
        self.memory = ConversationBufferMemory(memory_key="chat_history", return_messages=True)

        # Prepare tool info strings for the prompt
        tool_names_str = ", ".join([tool.name for tool in self.tools])
        formatted_tools_str = "\n".join([f"{tool.name}: {tool.description}" for tool in self.tools])

        # ✅ Correct prompt: keep chat_history as MessagesPlaceholder;
        # agent_scratchpad must be a STRING placeholder in an AI message.
        self.prompt_template = ChatPromptTemplate.from_messages(
            [
                ("system", self.system_prompt_content),
                MessagesPlaceholder(variable_name="chat_history"),
                ("human", "{input}"),
                ("ai", "{agent_scratchpad}"),
            ]
        )

        # Create ReAct agent with partial variables
        self.agent = create_react_agent(
            llm=self.llm,
            tools=self.tools,
            prompt=self.prompt_template.partial(
                tool_names=tool_names_str,
                tools=formatted_tools_str
            ),
        )

        self.agent_executor = AgentExecutor(
            agent=self.agent,
            tools=self.tools,
            memory=self.memory,
            verbose=True,
            handle_parsing_errors=True
        )

        self.display_message(
            "Agent: Ready! I'm using gpt-4.1-mini. I can tell you the time or add data to 'automation_sheet.xlsx' on your Desktop.",
            "Agent"
        )

    def display_message(self, message: str, sender: str):
        cursor = self.chat_display.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        if sender == "You":
            cursor.insertHtml(f'<p style="color:#007bff; text-align: right;"><b>You:</b> {message}</p>')
        elif sender == "System":
            cursor.insertHtml(f'<p style="color:#808080;"><b>{sender}:</b> {message}</p>')
        else:
            cursor.insertHtml(f'<p style="color:#28a745;"><b>{sender}:</b> {message}</p>')
        self.chat_display.setTextCursor(cursor)
        self.chat_display.ensureCursorVisible()

    def send_message(self):
        user_text = self.user_input.text().strip()
        if not user_text:
            return

        self.display_message(user_text, "You")
        self.user_input.clear()
        self.send_button.setEnabled(False)
        self.user_input.setEnabled(False)
        self.status_label.setText("Agent is thinking...")

        self.worker_thread = AgentWorker(self.agent_executor, user_text)
        self.worker_thread.response_signal.connect(self.handle_agent_response)
        self.worker_thread.error_signal.connect(self.handle_agent_error)
        self.worker_thread.start()

    def handle_agent_response(self, response_text: str):
        self.display_message(response_text, "Agent")
        self.send_button.setEnabled(True)
        self.user_input.setEnabled(True)
        self.user_input.setFocus()
        self.status_label.setText("Ready")

    def handle_agent_error(self, error_message: str):
        self.display_message(f"Error: {error_message}", "Agent")
        QMessageBox.critical(self, "Agent Error", error_message)
        self.send_button.setEnabled(True)
        self.user_input.setEnabled(True)
        self.user_input.setFocus()
        self.status_label.setText("Error occurred.")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ChatApp()
    window.show()
    sys.exit(app.exec())
