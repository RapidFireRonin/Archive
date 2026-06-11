import sys
import os
import platform
import sqlite3

def check_environment():
    print("=== Python Environment Check ===\n")
    
    # Python version
    print(f"Python Version: {sys.version}")
    print(f"Python Executable: {sys.executable}")
    print(f"Platform: {platform.platform()}")
    print(f"Working Directory: {os.getcwd()}")
    
    # Check SQLite
    print("\n=== SQLite Check ===")
    try:
        print(f"SQLite Version: {sqlite3.sqlite_version}")
        conn = sqlite3.connect(':memory:')
        cursor = conn.cursor()
        cursor.execute('SELECT sqlite_version()')
        print(f"SQLite Version (from query): {cursor.fetchone()[0]}")
        conn.close()
        print("✅ SQLite connection successful")
    except Exception as e:
        print(f"❌ SQLite error: {e}")
    
    # Check important directories
    print("\n=== Directory Check ===")
    for dir_path in ['.', 'app', 'app/static', 'app/templates', 'migrations']:
        exists = os.path.exists(dir_path)
        is_dir = os.path.isdir(dir_path) if exists else False
        print(f"{dir_path}: {'✅' if exists else '❌'} {'(directory)' if is_dir else '(file)' if exists else '(missing)'}")
    
    # Check important files
    print("\n=== File Check ===")
    for file_path in ['run.py', 'config.py', 'app/__init__.py', 'app/models.py']:
        exists = os.path.exists(file_path)
        print(f"{file_path}: {'✅' if exists else '❌'}")
    
    # Check environment variables
    print("\n=== Environment Variables ===")
    for var in ['FLASK_APP', 'FLASK_DEBUG', 'DATABASE_URL', 'SECRET_KEY']:
        value = os.environ.get(var, 'Not Set')
        print(f"{var}: {value}")
    
    print("\nEnvironment check completed!")

if __name__ == "__main__":
    check_environment()
