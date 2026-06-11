import sqlite3
import os

def test_sqlite():
    print("Testing SQLite functionality...")
    
    # Remove existing test database if it exists
    db_path = 'test_sqlite.db'
    if os.path.exists(db_path):
        os.remove(db_path)
    
    try:
        # Connect to SQLite database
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
        
        print("\nTest Results:")
        print("-" * 30)
        for row in rows:
            print(f"ID: {row[0]}, Name: {row[1]}, Value: {row[2]}")
        
        print("\n✅ SQLite test completed successfully!")
        return True
        
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        return False
    finally:
        # Close the connection
        if 'conn' in locals():
            conn.close()
        
        # Clean up the test database
        if os.path.exists(db_path):
            os.remove(db_path)

if __name__ == "__main__":
    if test_sqlite():
        print("\n✅ Tests passed!")
    else:
        print("\n❌ Tests failed")
