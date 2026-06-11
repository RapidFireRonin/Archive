"""
Demo script showing the Todo App features.
"""
from todo import TodoApp


def print_separator():
    """Print a visual separator."""
    print("\n" + "=" * 60 + "\n")


def demo():
    """Run a demonstration of the todo app features."""
    print("🎯 Todo App Demo")
    print_separator()
    
    # Create app
    app = TodoApp()
    
    # 1. Adding todos
    print("1. Adding Todos:")
    print("-" * 60)
    todo1 = app.add_todo("Buy groceries", "Milk, eggs, bread, coffee")
    print(f"   Added: {todo1}")
    
    todo2 = app.add_todo("Write project report", "Q4 performance analysis")
    print(f"   Added: {todo2}")
    
    todo3 = app.add_todo("Call dentist", "Schedule appointment for next month")
    print(f"   Added: {todo3}")
    
    todo4 = app.add_todo("Exercise", "30 minutes cardio")
    print(f"   Added: {todo4}")
    
    todo5 = app.add_todo("Read book", "Continue 'Clean Code' chapter 5")
    print(f"   Added: {todo5}")
    
    print_separator()
    
    # 2. List all todos
    print("2. Listing All Todos:")
    print("-" * 60)
    for todo in app.get_all_todos():
        print(f"   {todo}")
        if todo.description:
            print(f"      └─ {todo.description}")
    
    print(f"\n   Total: {app.count_all()} todos")
    print_separator()
    
    # 3. Complete some todos
    print("3. Completing Todos:")
    print("-" * 60)
    app.mark_completed(1)
    print(f"   ✓ Completed: Buy groceries")
    
    app.mark_completed(4)
    print(f"   ✓ Completed: Exercise")
    
    app.mark_completed(3)
    print(f"   ✓ Completed: Call dentist")
    print_separator()
    
    # 4. Show completed vs incomplete
    print("4. Status Overview:")
    print("-" * 60)
    print(f"   Total todos: {app.count_all()}")
    print(f"   Completed: {app.count_completed()}")
    print(f"   Incomplete: {app.count_incomplete()}")
    
    print("\n   Completed todos:")
    for todo in app.get_completed_todos():
        print(f"   {todo}")
    
    print("\n   Incomplete todos:")
    for todo in app.get_incomplete_todos():
        print(f"   {todo}")
    print_separator()
    
    # 5. Update a todo
    print("5. Updating a Todo:")
    print("-" * 60)
    print(f"   Before: {app.get_todo(2)}")
    app.update_todo(2, title="Write quarterly report", 
                    description="Q4 2024 performance analysis with graphs")
    print(f"   After:  {app.get_todo(2)}")
    print_separator()
    
    # 6. Add more todos
    print("6. Adding More Todos:")
    print("-" * 60)
    todo6 = app.add_todo("Review code", "Check pull requests")
    print(f"   Added: {todo6}")
    
    todo7 = app.add_todo("Team meeting", "Weekly standup at 10 AM")
    print(f"   Added: {todo7}")
    print_separator()
    
    # 7. Delete a todo
    print("7. Deleting a Todo:")
    print("-" * 60)
    print(f"   Deleting: {app.get_todo(5)}")
    app.delete_todo(5)
    print(f"   ✓ Todo deleted")
    print(f"   Remaining todos: {app.count_all()}")
    print_separator()
    
    # 8. Complete more and clear
    print("8. Clearing Completed Todos:")
    print("-" * 60)
    app.mark_completed(7)
    print(f"   Completed one more todo")
    print(f"   Before clear - Total: {app.count_all()}, Completed: {app.count_completed()}")
    
    cleared = app.clear_completed()
    print(f"   ✓ Cleared {cleared} completed todos")
    print(f"   After clear - Total: {app.count_all()}, Completed: {app.count_completed()}")
    print_separator()
    
    # 9. Save to file
    print("9. Saving to File:")
    print("-" * 60)
    filename = "demo_todos.json"
    app.save_to_file(filename)
    print(f"   ✓ Saved {app.count_all()} todos to '{filename}'")
    print_separator()
    
    # 10. Load from file
    print("10. Loading from File:")
    print("-" * 60)
    new_app = TodoApp()
    new_app.load_from_file(filename)
    print(f"   ✓ Loaded {new_app.count_all()} todos from '{filename}'")
    print("\n   Loaded todos:")
    for todo in new_app.get_all_todos():
        print(f"   {todo}")
    print_separator()
    
    # 11. Add new todo to loaded app
    print("11. Adding to Loaded App:")
    print("-" * 60)
    new_todo = new_app.add_todo("New task after loading")
    print(f"   Added: {new_todo}")
    print(f"   Notice the ID continues from previous sequence!")
    print_separator()
    
    # Summary
    print("✅ Demo Complete!")
    print("-" * 60)
    print("The app demonstrates:")
    print("   • Creating todos with titles and descriptions")
    print("   • Marking todos as completed/incomplete")
    print("   • Updating todo details")
    print("   • Deleting todos")
    print("   • Filtering by status")
    print("   • Clearing completed todos")
    print("   • Persisting to JSON file")
    print("   • Loading from file with ID continuity")
    print_separator()
    
    # Cleanup
    import os
    if os.path.exists(filename):
        os.remove(filename)
        print(f"Cleanup: Removed '{filename}'")


if __name__ == "__main__":
    demo()