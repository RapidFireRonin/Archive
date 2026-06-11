# AI Agent Project

This project bootstraps a fully functioning AI agent using PydanticAI and includes tools for code execution, terminal, and subprocess management. It is configured for use with the `uv` installer, and all dependencies are managed in a virtual environment.

## Features
- PydanticAI agent with code execution and terminal tools
- Ability to run local scripts and subprocesses
- Brave Search integration for web search capabilities

## Setup Instructions

1. **Install [uv](https://github.com/astral-sh/uv):**
   ```sh
   pip install uv
   ```
2. **Create and activate a virtual environment:**
   ```sh
   uv venv .venv
   .venv\Scripts\activate  # On Windows
   # or
   source .venv/bin/activate  # On Unix
   ```
3. **Install dependencies:**
   ```sh
   uv pip install -r requirements.txt
   ```
4. **Run the agent:**
   ```sh
   python main.py
   ```

---

## Requirements
- Python 3.10+
- uv (for fast dependency management)

## Usage
The agent can:
- Answer questions using Brave Search
- Execute local Python scripts
- Run shell commands and subprocesses

---

## Security Note
**Never run untrusted code with this agent.**
