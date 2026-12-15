"""Story 6: the items table gets `done`; an old database is upgraded when the app starts."""

import sqlite3

OLD = ["old one", "old two", "old three"]


def rows(db):
    conn = sqlite3.connect(db)
    try:
        return conn.execute("SELECT id, text, done FROM items ORDER BY id").fetchall()
    finally:
        conn.close()


def old_database(path):
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE items (id INTEGER PRIMARY KEY AUTOINCREMENT, text TEXT NOT NULL)")
    conn.executemany("INSERT INTO items (text) VALUES (?)", [(t,) for t in OLD])
    conn.commit()
    conn.close()


def test_old_database_is_upgraded_and_keeps_its_notes(run_app, tmp_path):
    db = tmp_path / "old.db"
    old_database(db)
    run_app(db=db).stop()
    assert rows(db) == [(1, "old one", 0), (2, "old two", 0), (3, "old three", 0)]


def test_starting_twice_changes_nothing(run_app, tmp_path):
    db = tmp_path / "old.db"
    old_database(db)
    run_app(db=db).stop()
    conn = sqlite3.connect(db)
    conn.execute("UPDATE items SET done = 1 WHERE id = 2")
    conn.commit()
    conn.close()
    run_app(db=db).stop()
    assert rows(db) == [(1, "old one", 0), (2, "old two", 1), (3, "old three", 0)]


def test_new_database_has_the_column_and_a_new_note_is_not_done(run_app, tmp_path):
    db = tmp_path / "new.db"
    run_app(db=db).stop()
    conn = sqlite3.connect(db)
    conn.execute("INSERT INTO items (text) VALUES ('no done given')")
    conn.commit()
    conn.close()
    assert rows(db) == [(1, "no done given", 0)]
