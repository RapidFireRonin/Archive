import sqlite3
import os

def test_sqlite():
    # Remove existing database file if it exists
    db_path = 'test_sqlite.db'
    if os.path.exists(db_path):
        os.remove(db_path)
    
    try:
        # Connect to SQLite database (creates it if it doesn't exist)
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Create a table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS test_table (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                value INTEGER
            )
        ''')
        
        # Insert some data
        cursor.execute("INSERT INTO test_table (name, value) VALUES (?, ?)", ("Test 1", 100))
        cursor.execute("INSERT INTO test_table (name, value) VALUES (?, ?)", ("Test 2", 200))
        
        # Commit the changes
        conn.commit()
        
        # Query the data
        cursor.execute("SELECT * FROM test_table")
        rows = cursor.fetchall()
        
        print("Test Results:")
        print("-" * 30)
        for row in rows:
            print(f"ID: {row[0]}, Name: {row[1]}, Value: {row[2]}")
        
        print("\n✅ SQLite test completed successfully!")
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")
    finally:
        # Close the connection
        if 'conn' in locals():
            conn.close()
        
        # Clean up the test database
        if os.path.exists(db_path):
            os.remove(db_path)

if __name__ == "__main__":
    test_sqlite()
