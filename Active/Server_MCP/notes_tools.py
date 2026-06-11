import os
from typing import List, Optional

NOTES_FILE = os.path.join(os.path.dirname(__file__), 'notes.txt')

def read_notes() -> List[str]:
    """Read all notes from notes.txt and return as a list of lines."""
    if not os.path.exists(NOTES_FILE):
        return []
    with open(NOTES_FILE, 'r', encoding='utf-8') as f:
        return [line.rstrip('\n') for line in f.readlines()]

def write_notes(notes: List[str]) -> None:
    """Overwrite notes.txt with the provided list of notes."""
    with open(NOTES_FILE, 'w', encoding='utf-8') as f:
        for note in notes:
            f.write(note + '\n')

def append_note(note: str) -> None:
    """Append a new note to notes.txt."""
    with open(NOTES_FILE, 'a', encoding='utf-8') as f:
        f.write(note + '\n')

def delete_note(index: Optional[int] = None, content: Optional[str] = None) -> bool:
    """Delete a note by index or by matching content. Returns True if a note was deleted."""
    notes = read_notes()
    if index is not None:
        if 0 <= index < len(notes):
            del notes[index]
            write_notes(notes)
            return True
        return False
    elif content is not None:
        for i, note in enumerate(notes):
            if note == content:
                del notes[i]
                write_notes(notes)
                return True
        return False
    return False
