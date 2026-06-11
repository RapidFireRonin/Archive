# database.py
import sqlite3

DB_FILE = 'goal_planner.db'

def get_connection():
    conn = sqlite3.connect(DB_FILE)
    return conn

def init_db():
    conn = get_connection()
    c = conn.cursor()
    try:
        # Create tables
        c.execute('''
            CREATE TABLE IF NOT EXISTS journals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tab TEXT,
                entry TEXT,
                date TEXT
            )
        ''')
        c.execute('''
            CREATE TABLE IF NOT EXISTS goals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tab TEXT,
                description TEXT,
                deadline TEXT,
                progress INTEGER,
                is_completed INTEGER
            )
        ''')
        c.execute('''
            CREATE TABLE IF NOT EXISTS chatbot_conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tab TEXT,
                question TEXT,
                answer TEXT,
                date TEXT
            )
        ''')
        c.execute('''
            CREATE TABLE IF NOT EXISTS habit_tracking (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tab TEXT,
                date TEXT,
                habit TEXT,
                status TEXT
            )
        ''')
        conn.commit()
    except Exception as e:
        print(f"An error occurred during database initialization: {e}")
    finally:
        conn.close()
