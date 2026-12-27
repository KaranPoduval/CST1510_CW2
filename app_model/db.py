"""
db.py - connects the rest of the app to the database.
"""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "DATA" / "app.db"     # __file__ is this file, so .parent.parent is the main folder


def connect_database(path=DB_PATH): # The tests pass their own path, so they never touch the real database
    """Open the database file (SQLite creates it if it doesn't exist) and return the connection."""
    path.parent.mkdir(exist_ok=True)
    return sqlite3.connect(path)
