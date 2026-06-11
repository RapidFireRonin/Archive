# Pydantic AI Chat Assistant

A modern PyQt6-based chat application powered by pydantic_ai and OpenAI's GPT models.

## Features

- **Modern PyQt6 UI**: Clean, responsive chat interface with message bubbles
- **Pydantic AI Integration**: Powered by the latest pydantic_ai framework
- **OpenAI GPT Support**: Uses GPT-3.5-turbo (configurable to GPT-4)
- **Async Processing**: Non-blocking UI with threaded AI responses
- **Environment Configuration**: Secure API key management with .env files
- **Error Handling**: Graceful error handling and user feedback

## Setup

### Prerequisites

- Python 3.8 or higher
- OpenAI API key (get one at https://platform.openai.com/api-keys)

### Installation

1. **Install dependencies using uv:**
   ```bash
   uv pip install -r requirements.txt
   ```

2. **Configure your OpenAI API key:**
   - Copy the `.env` file and add your OpenAI API key:
   ```bash
   OPENAI_API_KEY=your_actual_api_key_here
   ```

3. **Run the application:**
   ```bash
   python main.py
   ```

## Usage

1. Launch the application with `python main.py`
2. The chat window will open with a welcome message
3. Type your message in the input field at the bottom
4. Press Enter or click "Send" to send your message
5. The AI will respond in the chat area

## Project Structure

```
TRAE/
├── main.py              # Main PyQt6 application
├── requirements.txt     # Python dependencies
├── .env                 # Environment variables (API keys)
├── README.md           # This file
└── .venv/              # Virtual environment
```

## Dependencies

- **pydantic-ai**: Modern AI agent framework
- **PyQt6**: Cross-platform GUI toolkit
- **openai**: OpenAI API client
- **pydantic**: Data validation and settings management
- **python-dotenv**: Environment variable management
- **aiohttp**: Async HTTP client

## Configuration

### Environment Variables

- `OPENAI_API_KEY`: Your OpenAI API key (required)
- `MODEL_NAME`: OpenAI model to use (optional, defaults to gpt-3.5-turbo)

### Customization

You can customize the AI agent by modifying the system prompt in `main.py`:

```python
self.agent = Agent(
    model,
    system_prompt="Your custom system prompt here"
)
```

## Troubleshooting

### Common Issues

1. **"Please set your OPENAI_API_KEY environment variable"**
   - Make sure you've created a `.env` file with your API key
   - Verify the API key is valid and has sufficient credits

2. **"AI agent not initialized"**
   - Check your internet connection
   - Verify your OpenAI API key is correct
   - Ensure you have sufficient API credits

3. **PyQt6 installation issues**
   - On some systems, you may need to install additional system packages
   - Try: `pip install PyQt6 --force-reinstall`

## Development

### Adding New Features

The application is structured with clear separation of concerns:

- `ChatWindow`: Main UI class
- `ChatBubble`: Individual message display
- `ChatWorker`: Background thread for AI processing
- `ChatMessage`: Pydantic model for message structure

### Extending the AI Agent

You can extend the pydantic_ai agent with:
- Custom tools and functions
- Different models (GPT-4, Claude, etc.)
- Conversation memory and context
- Custom validation and response formatting

## License

This project is open source and available under the MIT License.