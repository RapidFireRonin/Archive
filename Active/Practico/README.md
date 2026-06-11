# Todo Application

A simple yet comprehensive todo application built in Python with full test coverage.

## Features

- ✅ **Create** todos with title and optional description
- ✅ **Read** todos (all, completed, or incomplete)
- ✅ **Update** todo details
- ✅ **Delete** todos
- ✅ **Mark** todos as completed or incomplete
- ✅ **Clear** all completed todos
- ✅ **Persist** todos to JSON file
- ✅ **CLI** interface for easy interaction

## Installation

No external dependencies required! Just Python 3.6+.

```bash
# Clone or download the files
# Run the app
python todo.py
```

## Usage

### Command Line Interface

Run the interactive CLI:

```bash
python todo.py
```

Available commands:
- `add` - Add a new todo
- `list` - List all todos
- `complete` - Mark a todo as completed
- `incomplete` - Mark a todo as incomplete
- `delete` - Delete a todo
- `clear` - Clear all completed todos
- `quit` - Exit the application

### As a Library

```python
from todo import TodoApp

# Create a new todo app
app = TodoApp()

# Add todos
todo1 = app.add_todo("Buy groceries", "Milk, eggs, bread")
todo2 = app.add_todo("Write report")

# Mark as completed
app.mark_completed(todo1.id)

# Get todos
all_todos = app.get_all_todos()
incomplete = app.get_incomplete_todos()
completed = app.get_completed_todos()

# Update a todo
app.update_todo(todo2.id, title="Write quarterly report")

# Delete a todo
app.delete_todo(todo2.id)

# Clear completed todos
app.clear_completed()

# Save to file
app.save_to_file("my_todos.json")

# Load from file
app.load_from_file("my_todos.json")

# Get counts
print(f"Total: {app.count_all()}")
print(f"Completed: {app.count_completed()}")
print(f"Incomplete: {app.count_incomplete()}")
```

## API Reference

### TodoItem Class

Represents a single todo item.

**Constructor:**
```python
TodoItem(title: str, description: str = "", completed: bool = False, todo_id: Optional[int] = None)
```

**Methods:**
- `mark_completed()` - Mark the todo as completed
- `mark_incomplete()` - Mark the todo as incomplete
- `update(title: Optional[str] = None, description: Optional[str] = None)` - Update todo details
- `to_dict() -> dict` - Convert to dictionary

**Properties:**
- `id` - Unique identifier
- `title` - Todo title
- `description` - Todo description
- `completed` - Completion status
- `created_at` - Creation timestamp
- `updated_at` - Last update timestamp

### TodoApp Class

Main application class for managing todos.

**Methods:**

- `add_todo(title: str, description: str = "") -> TodoItem` - Add a new todo
- `get_todo(todo_id: int) -> Optional[TodoItem]` - Get a todo by ID
- `get_all_todos() -> List[TodoItem]` - Get all todos
- `get_completed_todos() -> List[TodoItem]` - Get completed todos
- `get_incomplete_todos() -> List[TodoItem]` - Get incomplete todos
- `update_todo(todo_id: int, title: Optional[str] = None, description: Optional[str] = None) -> bool` - Update a todo
- `delete_todo(todo_id: int) -> bool` - Delete a todo
- `mark_completed(todo_id: int) -> bool` - Mark a todo as completed
- `mark_incomplete(todo_id: int) -> bool` - Mark a todo as incomplete
- `clear_completed() -> int` - Remove all completed todos (returns count)
- `count_all() -> int` - Get total count of todos
- `count_completed() -> int` - Get count of completed todos
- `count_incomplete() -> int` - Get count of incomplete todos
- `save_to_file(filename: str)` - Save todos to JSON file
- `load_from_file(filename: str)` - Load todos from JSON file

## Running Tests

The application includes comprehensive test coverage with 36 tests covering:
- TodoItem functionality
- TodoApp CRUD operations
- Error handling
- File persistence
- Integration workflows

Run all tests:

```bash
python -m unittest test_todo.py -v
```

Run specific test class:

```bash
python -m unittest test_todo.TestTodoApp -v
```

Run a single test:

```bash
python -m unittest test_todo.TestTodoApp.test_add_todo -v
```

### Test Coverage

- **TestTodoItem**: Tests for the TodoItem class (9 tests)
- **TestTodoApp**: Tests for the TodoApp class (25 tests)
- **TestTodoAppIntegration**: Integration tests for complete workflows (2 tests)

All tests include:
- Unit tests for individual methods
- Edge case testing (empty strings, non-existent IDs, etc.)
- Integration tests for complete workflows
- Persistence testing (save/load)

## Project Structure

```
.
├── todo.py          # Main application code
├── test_todo.py     # Comprehensive test suite
└── README.md        # This file
```

## Example Session

```
=== Simple Todo App ===
Commands: add, list, complete, incomplete, delete, clear, quit

Enter command: add
Title: Buy groceries
Description (optional): Milk, eggs, bread
✓ Added: ○ [1] Buy groceries

Enter command: add
Title: Write report
Description (optional): 
✓ Added: ○ [2] Write report

Enter command: list

Todos (2 incomplete, 0 completed):
  ○ [1] Buy groceries
    Milk, eggs, bread
  ○ [2] Write report

Enter command: complete
Todo ID: 1
✓ Marked todo 1 as completed

Enter command: list

Todos (1 incomplete, 1 completed):
  ✓ [1] Buy groceries
    Milk, eggs, bread
  ○ [2] Write report

Enter command: quit
```

## Features Demonstrated

1. **Object-Oriented Design**: Clean separation between TodoItem and TodoApp
2. **Type Hints**: Full type annotations for better code clarity
3. **Error Handling**: Proper validation and error messages
4. **Persistence**: JSON-based storage for todos
5. **Test Coverage**: 36 comprehensive tests with 100% pass rate
6. **CLI Interface**: User-friendly command-line interface
7. **Library Usage**: Can be imported and used as a library
8. **Documentation**: Comprehensive docstrings and README

## License

Free to use and modify as needed.