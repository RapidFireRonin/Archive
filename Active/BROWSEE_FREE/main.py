import asyncio
import os
from typing import Any, Dict, List
from datetime import datetime
from dotenv import load_dotenv
from pydantic_ai import Agent, RunContext
from pydantic_ai.common_tools.duckduckgo import duckduckgo_search_tool
from pydantic_ai.common_tools.tavily import tavily_search_tool
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
import subprocess
import sys
import tempfile
import io
from contextlib import redirect_stdout, redirect_stderr
import pyautogui
import time
import asyncio

# Load environment variables
load_dotenv()

console = Console()

class ConversationMemory:
    """Manages conversation history and context for the agent"""
    
    def __init__(self, max_history: int = 10):
        self.max_history = max_history
        self.conversation_history: List[Dict[str, Any]] = []
        self.session_start = datetime.now()
    
    def add_interaction(self, user_input: str, agent_response: str, tools_used: List[str] = None):
        """Add a user-agent interaction to memory"""
        interaction = {
            'timestamp': datetime.now().isoformat(),
            'user_input': user_input,
            'agent_response': agent_response,
            'tools_used': tools_used or []
        }
        
        self.conversation_history.append(interaction)
        
        # Keep only the most recent interactions
        if len(self.conversation_history) > self.max_history:
            self.conversation_history = self.conversation_history[-self.max_history:]
    
    def get_context_summary(self) -> str:
        """Generate a context summary for the agent"""
        if not self.conversation_history:
            return "This is the start of a new conversation."
        
        context_parts = []
        context_parts.append(f"Session started: {self.session_start.strftime('%Y-%m-%d %H:%M:%S')}")
        context_parts.append(f"Previous interactions: {len(self.conversation_history)}")
        
        # Add recent conversation context
        if len(self.conversation_history) > 0:
            context_parts.append("\nRecent conversation context:")
            for i, interaction in enumerate(self.conversation_history[-3:], 1):  # Last 3 interactions
                timestamp = datetime.fromisoformat(interaction['timestamp']).strftime('%H:%M')
                user_input = interaction['user_input'][:100] + "..." if len(interaction['user_input']) > 100 else interaction['user_input']
                context_parts.append(f"{i}. [{timestamp}] User: {user_input}")
                
                if interaction['tools_used']:
                    context_parts.append(f"   Tools used: {', '.join(interaction['tools_used'])}")
        
        return "\n".join(context_parts)
    
    def get_full_history(self) -> List[Dict[str, Any]]:
        """Get the complete conversation history"""
        return self.conversation_history.copy()
    
    def clear_history(self):
        """Clear conversation history"""
        self.conversation_history.clear()
        self.session_start = datetime.now()
    
    def export_history(self) -> str:
        """Export conversation history as formatted text"""
        if not self.conversation_history:
            return "No conversation history available."
        
        export_lines = []
        export_lines.append(f"BROWSEE Conversation History")
        export_lines.append(f"Session: {self.session_start.strftime('%Y-%m-%d %H:%M:%S')}")
        export_lines.append("=" * 50)
        
        for i, interaction in enumerate(self.conversation_history, 1):
            timestamp = datetime.fromisoformat(interaction['timestamp']).strftime('%Y-%m-%d %H:%M:%S')
            export_lines.append(f"\n[{i}] {timestamp}")
            export_lines.append(f"User: {interaction['user_input']}")
            export_lines.append(f"BROWSEE: {interaction['agent_response']}")
            if interaction['tools_used']:
                export_lines.append(f"Tools used: {', '.join(interaction['tools_used'])}")
            export_lines.append("-" * 30)
        
        return "\n".join(export_lines)

class CodeExecutor:
    """Safe Python code execution tool"""
    
    def execute_python(self, code: str) -> str:
        """Execute Python code safely and return result"""
        try:
            # Create a restricted execution environment
            safe_globals = {
                '__builtins__': {
                    'print': print,
                    'len': len,
                    'str': str,
                    'int': int,
                    'float': float,
                    'bool': bool,
                    'list': list,
                    'dict': dict,
                    'tuple': tuple,
                    'set': set,
                    'range': range,
                    'enumerate': enumerate,
                    'zip': zip,
                    'sum': sum,
                    'max': max,
                    'min': min,
                    'abs': abs,
                    'round': round,
                    'sorted': sorted,
                    'reversed': reversed,
                    'any': any,
                    'all': all,
                    'map': map,
                    'filter': filter,
                    'type': type,
                    'isinstance': isinstance,
                    'hasattr': hasattr,
                    'getattr': getattr,
                    'setattr': setattr,
                    'dir': dir,
                    'help': help,
                    'ord': ord,
                    'chr': chr,
                    'bin': bin,
                    'hex': hex,
                    'oct': oct,
                }
            }
            
            # Add safe modules
            import math
            import random
            import datetime
            import json
            import re
            
            safe_globals['math'] = math
            safe_globals['random'] = random
            safe_globals['datetime'] = datetime
            safe_globals['json'] = json
            safe_globals['re'] = re
            
            # Capture output
            stdout_capture = io.StringIO()
            stderr_capture = io.StringIO()
            
            local_vars = {}
            
            with redirect_stdout(stdout_capture), redirect_stderr(stderr_capture):
                exec(code, safe_globals, local_vars)
            
            output = stdout_capture.getvalue()
            errors = stderr_capture.getvalue()
            
            result = ""
            if output:
                result += f"Output:\n{output}"
            if errors:
                result += f"\nErrors:\n{errors}"
            if not output and not errors:
                # Check if there's a return value from the last expression
                try:
                    # Try to evaluate the last line as an expression
                    lines = code.strip().split('\n')
                    if lines:
                        last_line = lines[-1].strip()
                        if not last_line.startswith(('print', 'import', 'from', 'def', 'class', 'if', 'for', 'while', 'try', 'with')):
                            expr_result = eval(last_line, safe_globals, local_vars)
                            if expr_result is not None:
                                result = f"Result: {expr_result}"
                            else:
                                result = "Code executed successfully (no output)"
                        else:
                            result = "Code executed successfully (no output)"
                    else:
                        result = "Code executed successfully (no output)"
                except:
                    result = "Code executed successfully (no output)"
                    
            return result
            
        except Exception as e:
            return f"Error executing code: {str(e)}"

class TerminalTool:
    """Tool for visual Windows terminal automation using pyautogui"""
    
    def __init__(self):
        # Configure pyautogui settings
        pyautogui.FAILSAFE = True  # Move mouse to top-left corner to abort
        pyautogui.PAUSE = 0.5  # Pause between actions
        self.terminal_opened = False
        
    def open_terminal(self) -> str:
        """Open Windows Terminal or Command Prompt visually"""
        try:
            # Try to open Windows Terminal first (Win + R, then wt)
            pyautogui.hotkey('win', 'r')
            time.sleep(1)
            pyautogui.typewrite('wt')
            time.sleep(0.5)
            pyautogui.press('enter')
            time.sleep(2)  # Wait for terminal to open
            
            self.terminal_opened = True
            return "Windows Terminal opened successfully"
            
        except Exception as e:
            # Fallback to Command Prompt
            try:
                pyautogui.hotkey('win', 'r')
                time.sleep(1)
                pyautogui.typewrite('cmd')
                time.sleep(0.5)
                pyautogui.press('enter')
                time.sleep(2)
                
                self.terminal_opened = True
                return "Command Prompt opened successfully (fallback)"
                
            except Exception as e2:
                return f"Failed to open terminal: {str(e2)}"
    
    def execute_command_visually(self, command: str) -> str:
        """Type and execute a command in the terminal visually"""
        try:
            if not self.terminal_opened:
                open_result = self.open_terminal()
                if "Failed" in open_result:
                    return open_result
            
            # Type the command
            pyautogui.typewrite(command)
            time.sleep(0.5)
            
            # Press Enter to execute
            pyautogui.press('enter')
            time.sleep(1)  # Wait for command to execute
            
            return f"Command '{command}' executed visually in terminal"
            
        except Exception as e:
            return f"Error executing command visually: {str(e)}"
    
    def type_text(self, text: str) -> str:
        """Type text in the currently focused terminal"""
        try:
            pyautogui.typewrite(text)
            return f"Typed text: '{text}'"
        except Exception as e:
            return f"Error typing text: {str(e)}"
    
    def send_key(self, key: str) -> str:
        """Send a specific key to the terminal (enter, tab, ctrl+c, etc.)"""
        try:
            if '+' in key:
                # Handle key combinations like 'ctrl+c'
                keys = key.split('+')
                pyautogui.hotkey(*keys)
            else:
                pyautogui.press(key)
            
            return f"Key '{key}' sent to terminal"
        except Exception as e:
            return f"Error sending key: {str(e)}"
    
    def close_terminal(self) -> str:
        """Close the terminal window"""
        try:
            pyautogui.hotkey('alt', 'f4')
            self.terminal_opened = False
            return "Terminal closed"
        except Exception as e:
            return f"Error closing terminal: {str(e)}"



# Initialize tools and memory
code_executor = CodeExecutor()
terminal_tool = TerminalTool()
conversation_memory = ConversationMemory()

# Get API keys for search tools
tavily_api_key = os.getenv('TAVILY_API_KEY')

# Create search tools
search_tools = []

# Add DuckDuckGo search (no API key required)
search_tools.append(duckduckgo_search_tool())

# Add Tavily search if API key is available
if tavily_api_key:
    search_tools.append(tavily_search_tool(tavily_api_key))
else:
    console.print("[yellow]Note: TAVILY_API_KEY not found. Only DuckDuckGo search will be available.[/yellow]")

def create_agent_with_memory() -> Agent:
    """Create agent with dynamic system prompt that includes conversation context"""
    
    def get_dynamic_system_prompt() -> str:
        base_prompt = """
You are BROWSEE, an AI assistant with web search, code execution, visual terminal automation, and contextual memory.

You have access to:
1. Web search tools - Search the internet using DuckDuckGo and optionally Tavily
2. Python code executor - Execute Python code safely in a sandboxed environment
3. Visual terminal automation - Control Windows terminal/command prompt using pyautogui
4. Conversation memory - Remember previous interactions and maintain context

Always be helpful, accurate, and explain your actions clearly.
When searching, summarize key information found and provide relevant links.
When coding, explain what the code does before executing it.
Use your memory to provide contextual responses and reference previous conversations when relevant.

Available search engines:
- DuckDuckGo: Free web search, good for general queries
- Tavily: Advanced search with better context (if API key is configured)

For code execution, you can use standard Python libraries like math, random, datetime, json, and re.
The execution environment is sandboxed for security.

For terminal automation, you can:
- open_terminal: Open Windows Terminal or Command Prompt visually
- execute_command_visually: Type and execute commands in the terminal
- type_text: Type any text in the focused terminal
- send_key: Send specific keys (enter, tab, ctrl+c, etc.)
- close_terminal: Close the terminal window

WARNING: Terminal automation uses pyautogui and will control the user's screen visually. 
Always warn users before using terminal automation and ask for confirmation for potentially destructive commands.
The user can move their mouse to the top-left corner to abort any pyautogui operation.

Memory commands you can reference:
- Remember previous questions, answers, and context
- Reference earlier code executions or search results
- Maintain continuity across the conversation
"""
        
        # Add conversation context
        context = conversation_memory.get_context_summary()
        return f"{base_prompt}\n\nCONVERSATION CONTEXT:\n{context}"
    
    return Agent(
        'openai:gpt-4o',
        system_prompt=get_dynamic_system_prompt(),
        tools=search_tools + [
            code_executor.execute_python,
            terminal_tool.open_terminal,
            terminal_tool.execute_command_visually,
            terminal_tool.type_text,
            terminal_tool.send_key,
            terminal_tool.close_terminal
        ],
    )

# Initialize the agent
agent = create_agent_with_memory()

async def main():
    """Main application loop with memory integration"""
    console.print(Panel.fit(
        "[bold blue]BROWSEE AI Agent with Memory & Terminal Automation[/bold blue]\n"
        "Your AI assistant with web browsing, code execution, visual terminal control, and contextual memory\n\n"
        "Available capabilities:\n"
        "• Web browsing and search\n"
        "• Python code execution\n"
        "• Visual Windows terminal automation (pyautogui)\n"
        "• Content extraction\n"
        "• Contextual memory (remembers conversations)\n\n"
        "Special commands:\n"
        "• 'memory' - View conversation history\n"
        "• 'clear memory' - Clear conversation history\n"
        "• 'export memory' - Export conversation history\n"
        "• 'quit' - Exit\n\n"
        "[yellow]⚠️  Terminal automation will control your screen visually!\n"
        "Move mouse to top-left corner to abort any operation.[/yellow]\n",
        title="Welcome"
    ))
    
    try:
        while True:
            user_input = console.input("\n[bold green]You:[/bold green] ")
            
            if user_input.lower() in ['quit', 'exit', 'bye']:
                console.print("[yellow]Goodbye![/yellow]")
                break
            
            # Handle memory commands
            if user_input.lower() == 'memory':
                history = conversation_memory.get_full_history()
                if history:
                    console.print(Panel(
                        f"Conversation History ({len(history)} interactions):\n\n" +
                        "\n".join([f"{i+1}. [{datetime.fromisoformat(h['timestamp']).strftime('%H:%M')}] {h['user_input'][:50]}..." 
                                  for i, h in enumerate(history[-5:])]),  # Show last 5
                        title="Memory",
                        border_style="cyan"
                    ))
                else:
                    console.print("[yellow]No conversation history yet.[/yellow]")
                continue
            
            if user_input.lower() == 'clear memory':
                conversation_memory.clear_history()
                # Recreate agent with fresh context
                global agent
                agent = create_agent_with_memory()
                console.print("[green]Memory cleared![/green]")
                continue
            
            if user_input.lower() == 'export memory':
                export_text = conversation_memory.export_history()
                console.print(Panel(
                    export_text,
                    title="Exported Memory",
                    border_style="magenta"
                ))
                continue
            
            console.print("[blue]BROWSEE is thinking...[/blue]")
            
            try:
                # Recreate agent with updated context before each interaction
                agent = create_agent_with_memory()
                
                # Run the agent
                result = await agent.run(user_input)
                
                # Extract tools used from the result (if available)
                tools_used = []
                if hasattr(result, 'all_messages'):
                    for message in result.all_messages():
                        if hasattr(message, 'tool_calls') and message.tool_calls:
                            for tool_call in message.tool_calls:
                                if hasattr(tool_call, 'function') and hasattr(tool_call.function, 'name'):
                                    tools_used.append(tool_call.function.name)
                
                # Store interaction in memory
                conversation_memory.add_interaction(
                    user_input=user_input,
                    agent_response=result.data,
                    tools_used=tools_used
                )
                
                # Display the response
                console.print(Panel(
                    Markdown(result.data),
                    title="BROWSEE Response",
                    border_style="blue"
                ))
                
                # Show memory status
                history_count = len(conversation_memory.get_full_history())
                if history_count > 0:
                    console.print(f"[dim]Memory: {history_count} interactions stored[/dim]")
                
            except Exception as e:
                console.print(f"[red]Error: {str(e)}[/red]")
                # Still store failed interactions for context
                conversation_memory.add_interaction(
                    user_input=user_input,
                    agent_response=f"Error: {str(e)}",
                    tools_used=[]
                )
    
    finally:
        # Clean up (no browser to close with built-in tools)
        pass

if __name__ == "__main__":
    asyncio.run(main())
