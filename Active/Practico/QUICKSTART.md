# Quick Start Guide

Get started with the Todo App in 5 minutes!

## 🚀 Quick Installation

```bash
# No installation needed! Just Python 3.6+
# Download the files and you're ready to go
```

## 📝 Try It Now

### 1. Run the Demo

```bash
python demo.py
```

This will show you all the features in action!

### 2. Run the Interactive CLI

```bash
python todo.py
```

Then try these commands:
```
add
> Title: Learn Python
> Description: Complete tutorial

list
complete
> Todo ID: 1

list
quit
```

### 3. Use as a Library

Create a file `my_todos.py`:

```python
from todo import TodoApp

app = TodoApp()

# Add your todos
app.add_todo("Morning jog", "30 minutes in the park")
app.add_todo("Prepare presentation", "Sales meeting slides")
app.add_todo("Call client", "Follow up on proposal")

# Work with them
app.mark_completed(1)

# See what's left
for todo in app.get_incomplete_todos():
    print(todo)

# Save for later
app.save_to_file("my_todos.json")
```

## ✅ Run the Tests

```bash
python run_tests.py
```

You should see all 36 tests pass!

## 📚 What's Included

- `todo.py` - Main application (257 lines)
- `test_todo.py` - Comprehensive tests (474 lines, 36 tests)
- `demo.py` - Interactive demonstration
- `run_tests.py` - Test runner script
- `README.md` - Full documentation
- `QUICKSTART.md` - This file!

## 🎯 Key Features at a Glance

```python
from todo import TodoApp

app = TodoApp()

# CREATE
todo = app.add_todo("Buy milk", "2% organic")

# READ
todo = app.get_todo(1)
all_todos = app.get_all_todos()
done = app.get_completed_todos()
pending = app.get_incomplete_todos()

# UPDATE
app.update_todo(1, title="Buy oat milk")
app.mark_completed(1)
app.mark_incomplete(1)

# DELETE
app.delete_todo(1)
app.clear_completed()  # Delete all completed

# PERSIST
app.save_to_file("todos.json")
app.load_from_file("todos.json")

# COUNT
print(f"Total: {app.count_all()}")
print(f"Done: {app.count_completed()}")
print(f"Pending: {app.count_incomplete()}")
```

## 🧪 Test Coverage

All features are fully tested:

- **36 tests** covering all functionality
- **Unit tests** for individual methods
- **Integration tests** for complete workflows
- **Edge case testing** (empty strings, not found, etc.)
- **Persistence testing** (save/load functionality)

## 💡 Common Use Cases

### Daily Task Management

```python
app = TodoApp()
app.load_from_file("daily.json")

# Morning routine
app.add_todo("Check emails")
app.add_todo("Review calendar")
app.add_todo("Team standup at 9:30")

# Work through the day
for todo in app.get_incomplete_todos():
    print(f"Next: {todo}")
    # ... do the task ...
    app.mark_completed(todo.id)

app.save_to_file("daily.json")
```

### Project Tracking

```python
app = TodoApp()

# Add project tasks
app.add_todo("Design database schema", "PostgreSQL with migrations")
app.add_todo("Create API endpoints", "REST API with authentication")
app.add_todo("Write unit tests", "Aim for 80% coverage")
app.add_todo("Deploy to staging", "AWS EC2 instance")

# Track progress
print(f"Progress: {app.count_completed()}/{app.count_all()} tasks complete")
```

### Weekly Review

```python
app = TodoApp()
app.load_from_file("todos.json")

# See what's done
print("Completed this week:")
for todo in app.get_completed_todos():
    print(f"  ✓ {todo.title}")

# Clear and plan next week
app.clear_completed()
app.add_todo("Next week's priority 1")
app.add_todo("Next week's priority 2")

app.save_to_file("todos.json")
```

## 🎓 Learn More

Check out `README.md` for:
- Complete API reference
- All available methods
- Error handling
- Advanced usage examples

## 🤝 Need Help?

1. Read the docstrings in `todo.py`
2. Check the tests in `test_todo.py` for examples
3. Run `demo.py` to see all features
4. Read the full `README.md`

Happy todo-ing! 📋✨