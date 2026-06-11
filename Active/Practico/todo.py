"""
A simple Todo application with full CRUD operations.
"""
from typing import List, Optional
from datetime import datetime
import json


class TodoItem:
    """Represents a single todo item."""
    
    def __init__(self, title: str, description: str = "", completed: bool = False, todo_id: Optional[int] = None):
        self.id = todo_id
        self.title = title
        self.description = description
        self.completed = completed
        self.created_at = datetime.now()
        self.updated_at = datetime.now()
    
    def mark_completed(self):
        """Mark the todo item as completed."""
        self.completed = True
        self.updated_at = datetime.now()
    
    def mark_incomplete(self):
        """Mark the todo item as incomplete."""
        self.completed = False
        self.updated_at = datetime.now()
    
    def update(self, title: Optional[str] = None, description: Optional[str] = None):
        """Update todo item details."""
        if title is not None:
            self.title = title
        if description is not None:
            self.description = description
        self.updated_at = datetime.now()
    
    def to_dict(self) -> dict:
        """Convert todo item to dictionary."""
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'completed': self.completed,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }
    
    def __repr__(self):
        status = "✓" if self.completed else "○"
        return f"{status} [{self.id}] {self.title}"


class TodoApp:
    """Main Todo application class."""
    
    def __init__(self):
        self.todos: List[TodoItem] = []
        self._next_id = 1
    
    def add_todo(self, title: str, description: str = "") -> TodoItem:
        """Add a new todo item."""
        if not title or not title.strip():
            raise ValueError("Todo title cannot be empty")
        
        todo = TodoItem(title=title.strip(), description=description.strip(), todo_id=self._next_id)
        self.todos.append(todo)
        self._next_id += 1
        return todo
    
    def get_todo(self, todo_id: int) -> Optional[TodoItem]:
        """Get a todo item by ID."""
        for todo in self.todos:
            if todo.id == todo_id:
                return todo
        return None
    
    def get_all_todos(self) -> List[TodoItem]:
        """Get all todo items."""
        return self.todos.copy()
    
    def get_completed_todos(self) -> List[TodoItem]:
        """Get all completed todo items."""
        return [todo for todo in self.todos if todo.completed]
    
    def get_incomplete_todos(self) -> List[TodoItem]:
        """Get all incomplete todo items."""
        return [todo for todo in self.todos if not todo.completed]
    
    def update_todo(self, todo_id: int, title: Optional[str] = None, description: Optional[str] = None) -> bool:
        """Update a todo item."""
        todo = self.get_todo(todo_id)
        if todo is None:
            return False
        
        if title is not None and not title.strip():
            raise ValueError("Todo title cannot be empty")
        
        todo.update(title=title.strip() if title else None, description=description.strip() if description else None)
        return True
    
    def delete_todo(self, todo_id: int) -> bool:
        """Delete a todo item."""
        todo = self.get_todo(todo_id)
        if todo is None:
            return False
        
        self.todos.remove(todo)
        return True
    
    def mark_completed(self, todo_id: int) -> bool:
        """Mark a todo as completed."""
        todo = self.get_todo(todo_id)
        if todo is None:
            return False
        
        todo.mark_completed()
        return True
    
    def mark_incomplete(self, todo_id: int) -> bool:
        """Mark a todo as incomplete."""
        todo = self.get_todo(todo_id)
        if todo is None:
            return False
        
        todo.mark_incomplete()
        return True
    
    def clear_completed(self) -> int:
        """Remove all completed todos. Returns count of removed items."""
        completed = self.get_completed_todos()
        count = len(completed)
        for todo in completed:
            self.todos.remove(todo)
        return count
    
    def count_all(self) -> int:
        """Get total count of todos."""
        return len(self.todos)
    
    def count_completed(self) -> int:
        """Get count of completed todos."""
        return len(self.get_completed_todos())
    
    def count_incomplete(self) -> int:
        """Get count of incomplete todos."""
        return len(self.get_incomplete_todos())
    
    def save_to_file(self, filename: str):
        """Save todos to a JSON file."""
        data = {
            'next_id': self._next_id,
            'todos': [todo.to_dict() for todo in self.todos]
        }
        with open(filename, 'w') as f:
            json.dump(data, f, indent=2)
    
    def load_from_file(self, filename: str):
        """Load todos from a JSON file."""
        try:
            with open(filename, 'r') as f:
                data = json.load(f)
            
            self._next_id = data.get('next_id', 1)
            self.todos = []
            
            for todo_data in data.get('todos', []):
                todo = TodoItem(
                    title=todo_data['title'],
                    description=todo_data['description'],
                    completed=todo_data['completed'],
                    todo_id=todo_data['id']
                )
                todo.created_at = datetime.fromisoformat(todo_data['created_at'])
                todo.updated_at = datetime.fromisoformat(todo_data['updated_at'])
                self.todos.append(todo)
        except FileNotFoundError:
            # If file doesn't exist, start with empty list
            pass


def main():
    """Simple CLI interface for the todo app."""
    app = TodoApp()
    
    print("=== Simple Todo App ===")
    print("Commands: add, list, complete, incomplete, delete, clear, quit")
    print()
    
    while True:
        command = input("Enter command: ").strip().lower()
        
        if command == "quit" or command == "exit":
            break
        
        elif command == "add":
            title = input("Title: ").strip()
            description = input("Description (optional): ").strip()
            try:
                todo = app.add_todo(title, description)
                print(f"✓ Added: {todo}")
            except ValueError as e:
                print(f"✗ Error: {e}")
        
        elif command == "list":
            todos = app.get_all_todos()
            if not todos:
                print("No todos yet!")
            else:
                print(f"\nTodos ({app.count_incomplete()} incomplete, {app.count_completed()} completed):")
                for todo in todos:
                    print(f"  {todo}")
                    if todo.description:
                        print(f"    {todo.description}")
        
        elif command == "complete":
            try:
                todo_id = int(input("Todo ID: "))
                if app.mark_completed(todo_id):
                    print(f"✓ Marked todo {todo_id} as completed")
                else:
                    print(f"✗ Todo {todo_id} not found")
            except ValueError:
                print("✗ Invalid ID")
        
        elif command == "incomplete":
            try:
                todo_id = int(input("Todo ID: "))
                if app.mark_incomplete(todo_id):
                    print(f"✓ Marked todo {todo_id} as incomplete")
                else:
                    print(f"✗ Todo {todo_id} not found")
            except ValueError:
                print("✗ Invalid ID")
        
        elif command == "delete":
            try:
                todo_id = int(input("Todo ID: "))
                if app.delete_todo(todo_id):
                    print(f"✓ Deleted todo {todo_id}")
                else:
                    print(f"✗ Todo {todo_id} not found")
            except ValueError:
                print("✗ Invalid ID")
        
        elif command == "clear":
            count = app.clear_completed()
            print(f"✓ Cleared {count} completed todos")
        
        else:
            print("Unknown command. Available: add, list, complete, incomplete, delete, clear, quit")
        
        print()


if __name__ == "__main__":
    main()