# Desktop MCP Agent App

This project provides a desktop agent app with a beautiful PyQt UI, powered by FastMCP and Open Interpreter.

## Features
- **Chat with Agents:** Type prompts and receive responses from agents using MCP tools (Open Interpreter, notes, etc).
- **Agent Management:** Add, edit, or delete agents, each with different available tools, via a settings dialog.
- **Persistent Agents:** Agents and their tool configurations are saved in `agents.json`.
- **Automatic Server Launch:** The app automatically launches a local FastMCP server on startup.

## Usage

1. **Install dependencies:**
   ```sh
   pip install -r requirements.txt
   ```
   (Or use `uv pip install -r requirements.txt` for best performance)

2. **Run the desktop app:**
   ```sh
   python run_desktop_agent.py
   ```
   This will automatically start the MCP server and launch the PyQt UI.

3. **Interact:**
   - Type prompts in the chat window.
   - Use the "Agent Settings" button to manage agents and their tools.

## Structure
- `main.py` — Your existing MCP/Open Interpreter integration
- `server.py` — FastMCP server exposing MCP tools
- `run_desktop_agent.py` — Launcher for the PyQt app and MCP server
- `ui/` — PyQt UI code (main window, agent settings)
- `agent_manager.py` — Agent persistence logic
- `agents.json` — Persistent agent storage

## Requirements
- Python 3.8+
- PyQt5
- fastmcp
- open-interpreter
- requests

## Notes
- The MCP server is automatically managed; you do not need to run it manually.
- You can extend `server.py` to add more tools/resources as needed.

---

If you encounter issues or want to customize the UI or agent logic, just ask!