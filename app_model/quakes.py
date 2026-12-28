"""
quakes.py - loads the earthquakes from the database, plus the filters that several pages share.
"""

import pandas as pd
import streamlit as st

from app_model.db import DB_PATH, connect_database
from app_model.records import get_all_records, load_csv

CSV_PATH = DB_PATH.parent / "raw.csv" 

WINDOWS = {"1 day": 1, "7 days": 7, "30 days": 30, "90 days": 90, "1 year": 365}     # Text on the button: number of days

# Nicer headings for the tables on every page. %.1f means show 1 decimal place
TABLE_COLUMNS = {
    "time": "Time (UTC)",
    "place": "Place",
    "mag": st.column_config.NumberColumn("Magnitude", format="%.1f"),
    "depth": st.column_config.NumberColumn("Depth (km)", format="%.1f"),
}


# cache_data remembers the table, so moving a slider doesn't read 17,000 rows from the database again.
# When the data changes the saved copy is out of date, so the Manage page clears it with load_quakes.clear()
@st.cache_data
def load_quakes():
    """Load every quake into a pandas table. The table is empty if there is no data yet."""
    conn = connect_database()
    try:
        quakes = get_all_records(conn)
    except Exception: # The records table doesn't exist until load_data.py has been run
        quakes = pd.DataFrame()
        if CSV_PATH.exists():
            # Uses the load_csv function to create the table, then reads it back into a pandas table
            load_csv(conn, CSV_PATH)
            quakes = get_all_records(conn)
            
    conn.close()

    if not quakes.empty:
        # SQLite stores the times as text, so turn them back into dates. ISO8601 accepts times with or
        # without milliseconds (USGS has them, the Manage page doesn't), and coerce makes bad ones blank
        quakes["time"] = pd.to_datetime(quakes["time"], format="ISO8601", errors="coerce")
    return quakes


def stop_if_empty(quakes):
    """Show a message and stop the page if there is no data."""
    if quakes.empty:
        st.info("There is no data yet. Run `python load_data.py` in the terminal first.")
        st.stop()


def region_of(place):
    """Get the region from the end of a place name: '62 km E of Port Alsworth, Alaska' -> 'Alaska'."""
    if not isinstance(place, str): # A missing place isn't text, so it can't be split
        return "Unknown"
    return place.split(", ")[-1] # [-1] is the last part


def in_time_window(quakes, end_time, days):
    """Keep only the quakes from the given number of days before end_time."""
    start_time = end_time - pd.Timedelta(days=days)
    after_start = quakes["time"] > start_time # Gives True or False for every row
    before_end = quakes["time"] <= end_time
    return quakes[after_start & before_end] # Keeps the rows where both are True


def at_least_magnitude(quakes, min_magnitude):
    """Keep only the quakes at or above min_magnitude."""
    return quakes[quakes["mag"] >= min_magnitude]
