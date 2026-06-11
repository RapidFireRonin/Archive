# 🤖 BROWSEE AI Agent with Contextual Memory

BROWSEE is an advanced AI agent powered by Pydantic AI with web browsing, code execution, and **contextual memory** capabilities. It can search the internet, execute Python code safely, and remember previous conversations to provide contextual responses.

## ✨ Features

### 🧠 **NEW: Contextual Memory**
- **Conversation History**: Remembers previous interactions and maintains context
- **Smart Context**: References earlier conversations, code executions, and search results
- **Memory Management**: View, clear, and export conversation history
- **Session Continuity**: Maintains context across the entire conversation session

### 🔍 **Web Search & Browsing**
- **DuckDuckGo Search**: Free web search for general queries
- **Tavily Search**: Advanced search with better context (requires API key)
- **Content Extraction**: Extract and analyze web content
- **Real-time Information**: Access current information from the web

### 💻 **Code Execution**
- **Safe Python Environment**: Sandboxed code execution
- **Standard Libraries**: Access to math, random, datetime, json, re modules
- **Error Handling**: Comprehensive error reporting and debugging
- **Output Capture**: Captures both stdout and return values

### 🌐 **Modern Web Interface**
- **React-style UI**: Beautiful, responsive web interface
- **Real-time Chat**: WebSocket-powered instant messaging
- **Memory Controls**: Built-in memory management buttons
- **Quick Actions**: Pre-configured action buttons for common tasks
- **Typing Indicators**: Visual feedback during processing

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- OpenAI API key
- Optional: Tavily API key for enhanced search

### Installation

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd BROWSEE_FREE
   ```

2. **Install dependencies**:
   ```bash
   uv sync
   ```

3. **Set up environment variables**:
   ```bash
   cp .env.example .env
   ```
   
   Edit `.env` and add your API keys:
   ```env
   OPENAI_API_KEY=your_openai_api_key_here
   TAVILY_API_KEY=your_tavily_api_key_here  # Optional
   ```

4. **Test the installation**:
   ```bash
   uv run python test_agent.py
   ```

## 🎯 Usage

### Command Line Interface

Run the interactive CLI:
```bash
uv run main.py
```

**Memory Commands**:
- `memory` - View conversation history
- `clear memory` - Clear conversation history
- `export memory` - Export conversation history
- `quit` - Exit the application

### Web Interface

Start the web server:
```bash
uv run python web_server.py
```

Open your browser to: **http://localhost:8000**

**Web Memory Features**:
- 📚 **View Memory** button - Display conversation history
- 🧹 **Clear Memory** button - Reset conversation context
- Memory status indicator showing interaction count
- Special commands: `/memory` and `/clear memory`

## 🧠 Memory System

### How Memory Works

1. **Automatic Storage**: Every interaction is automatically stored with timestamp and context
2. **Context Integration**: Previous conversations are included in the agent's system prompt
3. **Smart Summarization**: Recent interactions are summarized for efficient context management
4. **Tool Tracking**: Remembers which tools were used in previous interactions

### Memory Features

- **Session Persistence**: Memory persists throughout the session
- **Configurable History**: Stores up to 10 recent interactions by default
- **Context Summary**: Provides condensed context to the agent
- **Export Capability**: Full conversation history export
- **Privacy Control**: Easy memory clearing for sensitive conversations

### Memory Commands

**CLI Commands**:
```bash
# View conversation history
memory

# Clear all conversation history
clear memory

# Export conversation history
export memory
```

**Web Commands**:
```bash
# View memory status
/memory

# Clear conversation history
/clear memory
```

## 🛠️ Configuration

### Environment Variables

```env
# Required
OPENAI_API_KEY=your_openai_api_key_here

# Optional - Enhanced search capabilities
TAVILY_API_KEY=your_tavily_api_key_here

# Optional - Alternative AI providers
ANTHROPIC_API_KEY=your_anthropic_api_key_here
GOOGLE_API_KEY=your_google_api_key_here
```

### Memory Configuration

You can customize memory settings in `main.py`:

```python
# Adjust maximum conversation history
conversation_memory = ConversationMemory(max_history=20)  # Default: 10
```

## 📁 Project Structure

```
BROWSEE_FREE/
├── main.py              # Main CLI application with memory
├── web_server.py        # Web interface with memory integration
├── test_agent.py        # Test suite
├── pyproject.toml       # Project dependencies
├── .env.example         # Environment template
├── static/              # Web UI assets
│   ├── app.js          # Frontend logic with memory features
│   └── styles.css      # Styling with memory UI
├── templates/           # HTML templates
│   └── index.html      # Main web interface
└── README.md           # This file
```

## 🔧 Advanced Usage

### Custom Memory Management

```python
from main import conversation_memory

# Get full conversation history
history = conversation_memory.get_full_history()

# Add custom interaction
conversation_memory.add_interaction(
    user_input="Custom question",
    agent_response="Custom response",
    tools_used=["search", "code_execution"]
)

# Export formatted history
export_text = conversation_memory.export_history()
```

### Memory-Aware Agent Creation

```python
from main import create_agent_with_memory

# Create agent with current memory context
agent = create_agent_with_memory()

# The agent automatically includes conversation context
result = await agent.run("Remember what we discussed about Python?")
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License.

## 🆘 Support

If you encounter any issues:

1. Check the test suite: `uv run python test_agent.py`
2. Verify your API keys in `.env`
3. Check the logs for detailed error messages
4. Ensure all dependencies are installed: `uv sync`

## 🎉 What's New in Memory Update

- ✅ **Contextual Memory System**: Full conversation history tracking
- ✅ **Memory Management**: View, clear, and export capabilities
- ✅ **Web Interface Integration**: Memory controls in web UI
- ✅ **Smart Context**: Previous conversations inform current responses
- ✅ **Session Persistence**: Memory maintained throughout session
- ✅ **Privacy Controls**: Easy memory clearing for sensitive data

---

**BROWSEE** - Your intelligent AI companion with memory, web browsing, and code execution capabilities! 🚀