"""
Comprehensive tests for the Todo application.
"""
import unittest
import os
import json
from datetime import datetime
from todo import TodoItem, TodoApp


class TestTodoItem(unittest.TestCase):
    """Test cases for TodoItem class."""
    
    def test_create_todo_item(self):
        """Test creating a new todo item."""
        todo = TodoItem(title="Test Todo", description="Test Description", todo_id=1)
        self.assertEqual(todo.id, 1)
        self.assertEqual(todo.title, "Test Todo")
        self.assertEqual(todo.description, "Test Description")
        self.assertFalse(todo.completed)
        self.assertIsInstance(todo.created_at, datetime)
        self.assertIsInstance(todo.updated_at, datetime)
    
    def test_create_todo_item_minimal(self):
        """Test creating a todo item with minimal parameters."""
        todo = TodoItem(title="Minimal Todo")
        self.assertEqual(todo.title, "Minimal Todo")
        self.assertEqual(todo.description, "")
        self.assertFalse(todo.completed)
    
    def test_mark_completed(self):
        """Test marking a todo as completed."""
        todo = TodoItem(title="Test", todo_id=1)
        self.assertFalse(todo.completed)
        
        original_updated_at = todo.updated_at
        todo.mark_completed()
        
        self.assertTrue(todo.completed)
        self.assertGreaterEqual(todo.updated_at, original_updated_at)
    
    def test_mark_incomplete(self):
        """Test marking a todo as incomplete."""
        todo = TodoItem(title="Test", completed=True, todo_id=1)
        self.assertTrue(todo.completed)
        
        todo.mark_incomplete()
        self.assertFalse(todo.completed)
    
    def test_update_title(self):
        """Test updating todo title."""
        todo = TodoItem(title="Old Title", todo_id=1)
        original_updated_at = todo.updated_at
        
        todo.update(title="New Title")
        
        self.assertEqual(todo.title, "New Title")
        self.assertGreaterEqual(todo.updated_at, original_updated_at)
    
    def test_update_description(self):
        """Test updating todo description."""
        todo = TodoItem(title="Test", description="Old Description", todo_id=1)
        
        todo.update(description="New Description")
        
        self.assertEqual(todo.description, "New Description")
        self.assertEqual(todo.title, "Test")  # Title unchanged
    
    def test_update_both(self):
        """Test updating both title and description."""
        todo = TodoItem(title="Old", description="Old Desc", todo_id=1)
        
        todo.update(title="New", description="New Desc")
        
        self.assertEqual(todo.title, "New")
        self.assertEqual(todo.description, "New Desc")
    
    def test_to_dict(self):
        """Test converting todo to dictionary."""
        todo = TodoItem(title="Test", description="Description", todo_id=1)
        todo_dict = todo.to_dict()
        
        self.assertEqual(todo_dict['id'], 1)
        self.assertEqual(todo_dict['title'], "Test")
        self.assertEqual(todo_dict['description'], "Description")
        self.assertFalse(todo_dict['completed'])
        self.assertIn('created_at', todo_dict)
        self.assertIn('updated_at', todo_dict)
    
    def test_repr(self):
        """Test string representation of todo."""
        todo = TodoItem(title="Test Todo", todo_id=1)
        self.assertIn("Test Todo", repr(todo))
        self.assertIn("[1]", repr(todo))
        self.assertIn("○", repr(todo))  # Incomplete marker
        
        todo.mark_completed()
        self.assertIn("✓", repr(todo))  # Completed marker


class TestTodoApp(unittest.TestCase):
    """Test cases for TodoApp class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.app = TodoApp()
    
    def test_add_todo(self):
        """Test adding a new todo."""
        todo = self.app.add_todo("Test Todo", "Test Description")
        
        self.assertEqual(todo.title, "Test Todo")
        self.assertEqual(todo.description, "Test Description")
        self.assertEqual(todo.id, 1)
        self.assertEqual(self.app.count_all(), 1)
    
    def test_add_multiple_todos(self):
        """Test adding multiple todos with auto-incrementing IDs."""
        todo1 = self.app.add_todo("Todo 1")
        todo2 = self.app.add_todo("Todo 2")
        todo3 = self.app.add_todo("Todo 3")
        
        self.assertEqual(todo1.id, 1)
        self.assertEqual(todo2.id, 2)
        self.assertEqual(todo3.id, 3)
        self.assertEqual(self.app.count_all(), 3)
    
    def test_add_todo_empty_title(self):
        """Test that adding a todo with empty title raises error."""
        with self.assertRaises(ValueError):
            self.app.add_todo("")
        
        with self.assertRaises(ValueError):
            self.app.add_todo("   ")
    
    def test_add_todo_strips_whitespace(self):
        """Test that whitespace is stripped from todo data."""
        todo = self.app.add_todo("  Test  ", "  Description  ")
        
        self.assertEqual(todo.title, "Test")
        self.assertEqual(todo.description, "Description")
    
    def test_get_todo(self):
        """Test retrieving a todo by ID."""
        todo1 = self.app.add_todo("Todo 1")
        todo2 = self.app.add_todo("Todo 2")
        
        retrieved = self.app.get_todo(1)
        self.assertEqual(retrieved, todo1)
        
        retrieved = self.app.get_todo(2)
        self.assertEqual(retrieved, todo2)
    
    def test_get_todo_not_found(self):
        """Test retrieving a non-existent todo."""
        self.app.add_todo("Todo 1")
        
        result = self.app.get_todo(999)
        self.assertIsNone(result)
    
    def test_get_all_todos(self):
        """Test retrieving all todos."""
        self.assertEqual(len(self.app.get_all_todos()), 0)
        
        self.app.add_todo("Todo 1")
        self.app.add_todo("Todo 2")
        
        all_todos = self.app.get_all_todos()
        self.assertEqual(len(all_todos), 2)
    
    def test_get_completed_todos(self):
        """Test retrieving only completed todos."""
        todo1 = self.app.add_todo("Todo 1")
        todo2 = self.app.add_todo("Todo 2")
        todo3 = self.app.add_todo("Todo 3")
        
        self.app.mark_completed(1)
        self.app.mark_completed(3)
        
        completed = self.app.get_completed_todos()
        self.assertEqual(len(completed), 2)
        self.assertIn(todo1, completed)
        self.assertIn(todo3, completed)
        self.assertNotIn(todo2, completed)
    
    def test_get_incomplete_todos(self):
        """Test retrieving only incomplete todos."""
        todo1 = self.app.add_todo("Todo 1")
        todo2 = self.app.add_todo("Todo 2")
        todo3 = self.app.add_todo("Todo 3")
        
        self.app.mark_completed(2)
        
        incomplete = self.app.get_incomplete_todos()
        self.assertEqual(len(incomplete), 2)
        self.assertIn(todo1, incomplete)
        self.assertIn(todo3, incomplete)
        self.assertNotIn(todo2, incomplete)
    
    def test_update_todo(self):
        """Test updating a todo."""
        self.app.add_todo("Old Title", "Old Description")
        
        result = self.app.update_todo(1, title="New Title", description="New Description")
        
        self.assertTrue(result)
        todo = self.app.get_todo(1)
        self.assertEqual(todo.title, "New Title")
        self.assertEqual(todo.description, "New Description")
    
    def test_update_todo_partial(self):
        """Test updating only some fields of a todo."""
        self.app.add_todo("Title", "Description")
        
        self.app.update_todo(1, title="New Title")
        todo = self.app.get_todo(1)
        self.assertEqual(todo.title, "New Title")
        self.assertEqual(todo.description, "Description")  # Unchanged
        
        self.app.update_todo(1, description="New Description")
        todo = self.app.get_todo(1)
        self.assertEqual(todo.title, "New Title")  # Still the new title
        self.assertEqual(todo.description, "New Description")
    
    def test_update_todo_not_found(self):
        """Test updating a non-existent todo."""
        result = self.app.update_todo(999, title="New Title")
        self.assertFalse(result)
    
    def test_update_todo_empty_title(self):
        """Test that updating with empty title raises error."""
        self.app.add_todo("Title")
        
        with self.assertRaises(ValueError):
            self.app.update_todo(1, title="")
    
    def test_delete_todo(self):
        """Test deleting a todo."""
        self.app.add_todo("Todo 1")
        self.app.add_todo("Todo 2")
        
        result = self.app.delete_todo(1)
        
        self.assertTrue(result)
        self.assertEqual(self.app.count_all(), 1)
        self.assertIsNone(self.app.get_todo(1))
        self.assertIsNotNone(self.app.get_todo(2))
    
    def test_delete_todo_not_found(self):
        """Test deleting a non-existent todo."""
        result = self.app.delete_todo(999)
        self.assertFalse(result)
    
    def test_mark_completed(self):
        """Test marking a todo as completed."""
        self.app.add_todo("Todo 1")
        
        result = self.app.mark_completed(1)
        
        self.assertTrue(result)
        todo = self.app.get_todo(1)
        self.assertTrue(todo.completed)
    
    def test_mark_completed_not_found(self):
        """Test marking a non-existent todo as completed."""
        result = self.app.mark_completed(999)
        self.assertFalse(result)
    
    def test_mark_incomplete(self):
        """Test marking a todo as incomplete."""
        self.app.add_todo("Todo 1")
        self.app.mark_completed(1)
        
        result = self.app.mark_incomplete(1)
        
        self.assertTrue(result)
        todo = self.app.get_todo(1)
        self.assertFalse(todo.completed)
    
    def test_mark_incomplete_not_found(self):
        """Test marking a non-existent todo as incomplete."""
        result = self.app.mark_incomplete(999)
        self.assertFalse(result)
    
    def test_clear_completed(self):
        """Test clearing all completed todos."""
        self.app.add_todo("Todo 1")
        self.app.add_todo("Todo 2")
        self.app.add_todo("Todo 3")
        self.app.add_todo("Todo 4")
        
        self.app.mark_completed(1)
        self.app.mark_completed(3)
        
        count = self.app.clear_completed()
        
        self.assertEqual(count, 2)
        self.assertEqual(self.app.count_all(), 2)
        self.assertIsNone(self.app.get_todo(1))
        self.assertIsNotNone(self.app.get_todo(2))
        self.assertIsNone(self.app.get_todo(3))
        self.assertIsNotNone(self.app.get_todo(4))
    
    def test_clear_completed_none(self):
        """Test clearing when there are no completed todos."""
        self.app.add_todo("Todo 1")
        self.app.add_todo("Todo 2")
        
        count = self.app.clear_completed()
        
        self.assertEqual(count, 0)
        self.assertEqual(self.app.count_all(), 2)
    
    def test_count_methods(self):
        """Test various count methods."""
        self.assertEqual(self.app.count_all(), 0)
        self.assertEqual(self.app.count_completed(), 0)
        self.assertEqual(self.app.count_incomplete(), 0)
        
        self.app.add_todo("Todo 1")
        self.app.add_todo("Todo 2")
        self.app.add_todo("Todo 3")
        
        self.assertEqual(self.app.count_all(), 3)
        self.assertEqual(self.app.count_completed(), 0)
        self.assertEqual(self.app.count_incomplete(), 3)
        
        self.app.mark_completed(1)
        self.app.mark_completed(2)
        
        self.assertEqual(self.app.count_all(), 3)
        self.assertEqual(self.app.count_completed(), 2)
        self.assertEqual(self.app.count_incomplete(), 1)
    
    def test_save_and_load(self):
        """Test saving and loading todos to/from file."""
        test_file = "test_todos.json"
        
        try:
            # Add some todos
            self.app.add_todo("Todo 1", "Description 1")
            self.app.add_todo("Todo 2", "Description 2")
            self.app.mark_completed(1)
            
            # Save to file
            self.app.save_to_file(test_file)
            
            # Create new app and load
            new_app = TodoApp()
            new_app.load_from_file(test_file)
            
            # Verify data
            self.assertEqual(new_app.count_all(), 2)
            self.assertEqual(new_app.count_completed(), 1)
            
            todo1 = new_app.get_todo(1)
            self.assertEqual(todo1.title, "Todo 1")
            self.assertEqual(todo1.description, "Description 1")
            self.assertTrue(todo1.completed)
            
            todo2 = new_app.get_todo(2)
            self.assertEqual(todo2.title, "Todo 2")
            self.assertFalse(todo2.completed)
            
            # Verify ID continues from where it left off
            new_todo = new_app.add_todo("Todo 3")
            self.assertEqual(new_todo.id, 3)
            
        finally:
            # Clean up
            if os.path.exists(test_file):
                os.remove(test_file)
    
    def test_load_from_nonexistent_file(self):
        """Test loading from a file that doesn't exist."""
        # Should not raise an error, just start with empty list
        self.app.load_from_file("nonexistent_file.json")
        self.assertEqual(self.app.count_all(), 0)
    
    def test_save_empty_list(self):
        """Test saving an empty todo list."""
        test_file = "test_empty.json"
        
        try:
            self.app.save_to_file(test_file)
            
            with open(test_file, 'r') as f:
                data = json.load(f)
            
            self.assertEqual(data['todos'], [])
            self.assertEqual(data['next_id'], 1)
            
        finally:
            if os.path.exists(test_file):
                os.remove(test_file)


class TestTodoAppIntegration(unittest.TestCase):
    """Integration tests for complete workflows."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.app = TodoApp()
    
    def test_complete_workflow(self):
        """Test a complete todo workflow."""
        # Add todos
        todo1 = self.app.add_todo("Buy groceries", "Milk, eggs, bread")
        todo2 = self.app.add_todo("Write report")
        todo3 = self.app.add_todo("Call mom")
        
        # Verify initial state
        self.assertEqual(self.app.count_all(), 3)
        self.assertEqual(self.app.count_incomplete(), 3)
        
        # Complete some todos
        self.app.mark_completed(todo1.id)
        self.app.mark_completed(todo3.id)
        
        self.assertEqual(self.app.count_completed(), 2)
        self.assertEqual(self.app.count_incomplete(), 1)
        
        # Update a todo
        self.app.update_todo(todo2.id, description="Quarterly report")
        updated = self.app.get_todo(todo2.id)
        self.assertEqual(updated.description, "Quarterly report")
        
        # Add more and clear completed
        self.app.add_todo("New task")
        self.app.clear_completed()
        
        self.assertEqual(self.app.count_all(), 2)
        all_todos = self.app.get_all_todos()
        self.assertTrue(all(not todo.completed for todo in all_todos))
    
    def test_persistence_workflow(self):
        """Test saving, loading, and continuing work."""
        test_file = "test_persistence.json"
        
        try:
            # Session 1: Create and save
            self.app.add_todo("Task 1")
            self.app.add_todo("Task 2")
            self.app.mark_completed(1)
            self.app.save_to_file(test_file)
            
            # Session 2: Load and continue
            app2 = TodoApp()
            app2.load_from_file(test_file)
            
            self.assertEqual(app2.count_all(), 2)
            self.assertEqual(app2.count_completed(), 1)
            
            # Add more tasks
            todo3 = app2.add_todo("Task 3")
            self.assertEqual(todo3.id, 3)
            
            # Save again
            app2.save_to_file(test_file)
            
            # Session 3: Load again
            app3 = TodoApp()
            app3.load_from_file(test_file)
            
            self.assertEqual(app3.count_all(), 3)
            self.assertIsNotNone(app3.get_todo(3))
            
        finally:
            if os.path.exists(test_file):
                os.remove(test_file)


if __name__ == "__main__":
    unittest.main()