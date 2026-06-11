import sqlite3
import json
from typing import List, Optional
from models import CalendarEvent
from datetime import datetime
import os

# Database file path
DB_PATH = "nova_cal.db"

def get_connection() -> sqlite3.Connection:
    """Get database connection with row factory."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db() -> None:
    """Initialize the database with required tables."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        
        # Create events table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                start TEXT NOT NULL,
                end TEXT NOT NULL,
                description TEXT DEFAULT '',
                recurrence TEXT,
                color TEXT DEFAULT 'blue',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create settings table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        conn.commit()
        print("Database initialized successfully")
        
    except Exception as e:
        print(f"Error initializing database: {e}")
        conn.rollback()
    finally:
        conn.close()

def load_events() -> List[CalendarEvent]:
    """Load all events from the database."""
    conn = get_connection()
    events = []
    
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, title, start, end, description, recurrence, color
            FROM events
            ORDER BY start ASC
        """)
        
        rows = cursor.fetchall()
        for row in rows:
            event_data = {
                "id": row["id"],
                "title": row["title"],
                "start": row["start"],
                "end": row["end"],
                "description": row["description"] or "",
                "recurrence": row["recurrence"],
                "color": row["color"] or "blue"
            }
            events.append(CalendarEvent.from_dict(event_data))
            
    except Exception as e:
        print(f"Error loading events: {e}")
    finally:
        conn.close()
    
    return events

def save_event(event: CalendarEvent) -> bool:
    """Save or update an event in the database."""
    conn = get_connection()
    
    try:
        cursor = conn.cursor()
        
        # Check if event exists
        cursor.execute("SELECT id FROM events WHERE id = ?", (event.id,))
        exists = cursor.fetchone() is not None
        
        if exists:
            # Update existing event
            cursor.execute("""
                UPDATE events 
                SET title = ?, start = ?, end = ?, description = ?, 
                    recurrence = ?, color = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (
                event.title,
                event.start.isoformat(),
                event.end.isoformat(),
                event.description,
                event.recurrence,
                event.color,
                event.id
            ))
        else:
            # Insert new event
            cursor.execute("""
                INSERT INTO events (id, title, start, end, description, recurrence, color)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                event.id,
                event.title,
                event.start.isoformat(),
                event.end.isoformat(),
                event.description,
                event.recurrence,
                event.color
            ))
        
        conn.commit()
        return True
        
    except Exception as e:
        print(f"Error saving event: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()

def delete_event(event_id: str) -> bool:
    """Delete an event from the database."""
    conn = get_connection()
    
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM events WHERE id = ?", (event_id,))
        conn.commit()
        return cursor.rowcount > 0
        
    except Exception as e:
        print(f"Error deleting event: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()

def get_events_by_date_range(start_date: datetime, end_date: datetime) -> List[CalendarEvent]:
    """Get events within a specific date range."""
    conn = get_connection()
    events = []
    
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, title, start, end, description, recurrence, color
            FROM events
            WHERE start <= ? AND end >= ?
            ORDER BY start ASC
        """, (end_date.isoformat(), start_date.isoformat()))
        
        rows = cursor.fetchall()
        for row in rows:
            event_data = {
                "id": row["id"],
                "title": row["title"],
                "start": row["start"],
                "end": row["end"],
                "description": row["description"] or "",
                "recurrence": row["recurrence"],
                "color": row["color"] or "blue"
            }
            events.append(CalendarEvent.from_dict(event_data))
            
    except Exception as e:
        print(f"Error loading events by date range: {e}")
    finally:
        conn.close()
    
    return events

def save_setting(key: str, value: str) -> bool:
    """Save a setting to the database."""
    conn = get_connection()
    
    try:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO settings (key, value, updated_at)
            VALUES (?, ?, CURRENT_TIMESTAMP)
        """, (key, value))
        
        conn.commit()
        return True
        
    except Exception as e:
        print(f"Error saving setting: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()

def get_setting(key: str, default: str = None) -> Optional[str]:
    """Get a setting from the database."""
    conn = get_connection()
    
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT value FROM settings WHERE key = ?", (key,))
        row = cursor.fetchone()
        return row["value"] if row else default
        
    except Exception as e:
        print(f"Error getting setting: {e}")
        return default
    finally:
        conn.close()