"""
schema.py - creates the users and shakemaps tables. (records is created from the CSV by load_csv.)
"""


def create_user_table(conn):
    """Create the users table if it is not there yet."""
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            username      TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            role          TEXT DEFAULT 'user'
        )
    """)
    conn.commit()


def create_shakemap_table(conn):
    """Create the shakemaps table if it is not there yet.

    The id is the same one as in records, so they can be matched up.
    """
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS shakemaps (
            id      TEXT PRIMARY KEY,
            geojson TEXT NOT NULL
        )
    """)
    conn.commit()
