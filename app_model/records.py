"""
records.py - the SQL for the earthquakes, which are stored in the 'records' table.

The table is made from raw.csv, so it has the same columns. SQLite also gives every row its own number
(rowid), which the app shows as row_id and uses to pick the row to edit or delete.
"""

import pandas as pd

TABLE = "records"


def load_csv(conn, csv_path):
    """Copy a CSV file into the records table (replacing what was there). Returns the number of rows."""
    df = pd.read_csv(csv_path)
    df.to_sql(TABLE, conn, if_exists="replace", index=False)
    return len(df)


def get_columns(conn):
    """Get the column names of the records table."""
    cur = conn.cursor()
    cur.execute(f"SELECT * FROM {TABLE} LIMIT 0") # Gets no rows, just the information about the columns
    return [column[0] for column in cur.description] # The name is the first thing in each column's tuple


def get_all_records(conn):
    """Get every row as a pandas table, with row_id as the first column."""
    return pd.read_sql(f"SELECT rowid AS row_id, * FROM {TABLE}", conn)


def count_records(conn):
    """Count the rows in the table."""
    cur = conn.cursor()
    cur.execute(f"SELECT COUNT(*) FROM {TABLE}")
    return cur.fetchone()[0]


def _check_column(conn, column):
    """Stop if the column isn't a real one. A ? only works for values, so column names need their own check."""
    if column not in get_columns(conn):
        raise ValueError(f"Unknown column: {column}")


def search_records(conn, column, text):
    """Find the rows where a column contains some text."""
    _check_column(conn, column)
    sql = f"SELECT rowid AS row_id, * FROM {TABLE} WHERE {column} LIKE ?"
    return pd.read_sql(sql, conn, params=(f"%{text}%",)) # % means anything can come before or after the text


def add_record(conn, values):
    """Add one row. values is a dictionary of {column: value}."""
    for column in values:
        _check_column(conn, column)
    names = ", ".join(values) # Like "time, place, mag"
    marks = ", ".join("?" for _ in values) # One ? for each value, like "?, ?, ?"
    cur = conn.cursor()
    cur.execute(f"INSERT INTO {TABLE} ({names}) VALUES ({marks})", tuple(values.values()))
    conn.commit()


def update_record(conn, row_id, column, value):
    """Change one value in one row. Returns how many rows changed (0 if the row_id doesn't exist)."""
    _check_column(conn, column)
    cur = conn.cursor()
    cur.execute(f"UPDATE {TABLE} SET {column} = ? WHERE rowid = ?", (value, row_id)) # Without WHERE, every row would change
    conn.commit()
    return cur.rowcount


def delete_record(conn, row_id):
    """Delete one row. Returns how many rows were deleted."""
    cur = conn.cursor()
    cur.execute(f"DELETE FROM {TABLE} WHERE rowid = ?", (row_id,))
    conn.commit()
    return cur.rowcount
