"""The notes store: one SQLite table, `items`."""

import sqlite3

MAX_LENGTH = 200


def connect(path):
    """Open the database, making the table if it is missing and adding `done` to an old one."""
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute("CREATE TABLE IF NOT EXISTS items (id INTEGER PRIMARY KEY AUTOINCREMENT, text TEXT NOT NULL)")
    columns = [row["name"] for row in db.execute("PRAGMA table_info(items)")]
    if "done" not in columns:
        with db:
            db.execute("ALTER TABLE items ADD COLUMN done INTEGER NOT NULL DEFAULT 0")
    return db


def check_text(text):
    """Why a note's text is refused, or None. A note always has text (design.md)."""
    if not isinstance(text, str):
        return "Text must be a string."
    if not text.strip():
        return "Text is empty."
    if len(text) > MAX_LENGTH:
        return f"Text is longer than {MAX_LENGTH} characters."
    return None


def add_item(db, text):
    """Store a note and return its id; ValueError with the reason when the text is refused."""
    reason = check_text(text)
    if reason:
        raise ValueError(reason)
    with db:
        cursor = db.execute("INSERT INTO items (text) VALUES (?)", (text,))
    return cursor.lastrowid


def _note(row):
    return {"id": row["id"], "text": row["text"], "done": bool(row["done"])}


def list_items(db):
    """Newest first."""
    return [_note(row) for row in db.execute("SELECT id, text, done FROM items ORDER BY id DESC")]


def get_item(db, item_id):
    row = db.execute("SELECT id, text, done FROM items WHERE id = ?", (item_id,)).fetchone()
    return _note(row) if row else None


def delete_item(db, item_id):
    """True when a note was deleted."""
    with db:
        return db.execute("DELETE FROM items WHERE id = ?", (item_id,)).rowcount > 0


def set_done(db, item_id, done):
    with db:
        db.execute("UPDATE items SET done = ? WHERE id = ?", (int(done), item_id))
