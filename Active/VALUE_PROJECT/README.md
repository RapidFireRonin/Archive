# NovaCal - AI-Driven Calendar Web App

NovaCal is a self-contained, AI-driven calendar web application built in pure Python using Reflex for the frontend and SQLite for storage. It features natural language processing for calendar management, drag-and-drop event handling, and a responsive design.

## Features

- 🗓️ **Multiple View Modes**: Day, week, and month calendar views
- 🤖 **AI Assistant**: Natural language event creation and management
- 🎨 **Modern UI**: Responsive design with TailwindCSS styling
- 📱 **Drag & Drop**: Move and resize events with intuitive interactions
- 💾 **Offline Storage**: SQLite database for local data persistence
- 🚀 **Easy Deployment**: Pure Python stack, deploy anywhere

## Quick Start

### Prerequisites

- Python 3.8 or higher
- OpenAI API key (set as environment variable)

### Installation

1. **Clone or download the project**
   ```bash
   cd VALUE_PROJECT
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up OpenAI API key**
   
   **Windows:**
   ```cmd
   set OPENAI_API_KEY=your_api_key_here
   ```
   
   **macOS/Linux:**
   ```bash
   export OPENAI_API_KEY=your_api_key_here
   ```
   
   Or create a `.env` file in the project root:
   ```
   OPENAI_API_KEY=your_api_key_here
   ```

4. **Run the application**
   ```bash
   python app.py
   ```

5. **Open your browser**
   Navigate to `http://localhost:3000`

## Usage

### Calendar Views

- **Month View**: Overview of the entire month with event previews
- **Week View**: Detailed week layout with hourly time slots
- **Day View**: Focused single-day view with full event details

### Creating Events

#### Manual Creation
1. Click the "+ New Event" button
2. Fill in the event details in the modal
3. Choose a color and set the time
4. Click "Create Event"

#### AI-Powered Creation
Use the AI assistant sidebar to create events with natural language:

- "Schedule a meeting tomorrow at 2 PM"
- "Block mornings for gym this week"
- "Add lunch with Sarah on Friday at noon"
- "Create a 2-hour workshop next Tuesday at 10 AM"

### Managing Events

#### Editing Events
- Click on any event to open the edit modal
- Modify title, time, description, or color
- Click "Update Event" to save changes

#### AI Commands
- "Move my 3 PM meeting to 4 PM"
- "Delete the gym session on Monday"
- "Change the workshop title to 'Advanced Python'"

### AI Assistant Commands

The AI assistant understands various natural language patterns:

**Adding Events:**
- "Schedule [event] on [date] at [time]"
- "Add [event] from [start time] to [end time]"
- "Block [time period] for [activity]"

**Moving Events:**
- "Move [event] to [new time]"
- "Reschedule [event] for [new date/time]"

**Deleting Events:**
- "Delete [event]"
- "Cancel my [event] on [date]"
- "Remove [event]"

## Project Structure

```
nova_cal/
├── app.py               # Main Reflex application entry point
├── state.py             # Reactive state management
├── models.py            # Pydantic data models
├── db.py                # SQLite database operations
├── requirements.txt     # Python dependencies
├── README.md           # This file
│
├── components/          # UI components
│   ├── calendar_view.py # Main calendar grid rendering
│   ├── day_cell.py      # Individual calendar cells
│   ├── event_card.py    # Event display components
│   └── edit_modal.py    # Event creation/editing modal
│
└── ai/                  # AI processing modules
    ├── intent_parser.py # Natural language processing
    └── scheduler.py     # Command validation and execution
```

## Technical Details

### Tech Stack
- **Frontend**: Reflex (Python-based reactive framework)
- **Styling**: TailwindCSS
- **Backend**: Pure Python
- **Database**: SQLite
- **AI**: OpenAI GPT API
- **State Management**: Reflex reactive state

### Data Models

**CalendarEvent**
- `id`: Unique identifier
- `title`: Event title
- `start`: Start datetime
- `end`: End datetime
- `description`: Optional description
- `color`: Visual theme color
- `recurrence`: Future support for recurring events

### AI Integration

The AI system consists of two main components:

1. **Intent Parser** (`ai/intent_parser.py`)
   - Processes natural language input
   - Converts to structured JSON commands
   - Handles context and existing events

2. **Scheduler** (`ai/scheduler.py`)
   - Validates AI commands
   - Applies business rules and constraints
   - Manages event conflicts and suggestions

## Configuration

### Environment Variables

- `OPENAI_API_KEY`: Your OpenAI API key (required)

### Settings

The application includes configurable settings in `models.py`:

- Work hours (default: 9 AM - 5 PM)
- Default event duration (default: 1 hour)
- Overlap prevention
- Week start day

## Development

### Running in Development Mode

```bash
# Install development dependencies
pip install -r requirements.txt

# Run with hot reload
reflex run --env dev
```

### Code Structure

- **Components**: Reusable UI components in `components/`
- **State Management**: Centralized in `state.py`
- **Database**: Simple SQLite operations in `db.py`
- **AI Logic**: Separated into `ai/` module

## Deployment

### Local Deployment
The application runs locally by default. Simply run `python app.py` and access via `http://localhost:3000`.

### Cloud Deployment
NovaCal can be deployed to any Python-friendly hosting service:

- **Heroku**: Add a `Procfile` with `web: python app.py`
- **Railway**: Direct Python app deployment
- **DigitalOcean App Platform**: Python runtime support
- **AWS/GCP/Azure**: Container or serverless deployment

### Docker Deployment

Create a `Dockerfile`:
```dockerfile
FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 3000
CMD ["python", "app.py"]
```

## Troubleshooting

### Common Issues

1. **OpenAI API Key Error**
   - Ensure your API key is set as an environment variable
   - Check that you have sufficient API credits

2. **Database Issues**
   - Delete `nova_cal.db` to reset the database
   - Check file permissions in the project directory

3. **Import Errors**
   - Ensure all dependencies are installed: `pip install -r requirements.txt`
   - Check Python version compatibility (3.8+)

4. **Port Already in Use**
   - Change the port in `app.py`: `app.run(port=8000)`
   - Or kill the process using port 3000

### Debug Mode

Enable debug logging by adding to `app.py`:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is open source and available under the MIT License.

## Support

For issues and questions:
1. Check the troubleshooting section
2. Review existing GitHub issues
3. Create a new issue with detailed information

---

**NovaCal** - Making calendar management intelligent and intuitive! 🚀