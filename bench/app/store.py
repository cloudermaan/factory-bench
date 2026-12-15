"""The notes store: one SQLite table, `items`."""

import sqlite3


def connect(path):
    """Open the database, making the table if it is missing."""
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute("CREATE TABLE IF NOT EXISTS items (id INTEGER PRIMARY KEY AUTOINCREMENT, text TEXT NOT NULL)")
    return db


def check_text(text):
    """Why a note's text is refused, or None. A note always has text (design.md)."""
    if not text.strip():
        return "Text is empty."
    return None


def add_item(db, text):
    """Store a note and return its id; ValueError with the reason when the text is refused."""
    reason = check_text(text)
    if reason:
        raise ValueError(reason)
    with db:
        cursor = db.execute("INSERT INTO items (text) VALUES (?)", (text,))
    return cursor.lastrowid


def list_items(db):
    return [dict(row) for row in db.execute("SELECT id, text FROM items ORDER BY id")]
