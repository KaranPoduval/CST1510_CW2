"""
views/manage.py - add, edit and delete earthquakes in the database.

The SQL for each one is in app_model/records.py. After every change, load_quakes.clear() throws away
the remembered table so the other pages load the new data.
"""

from datetime import datetime

import streamlit as st

from app_model.db import connect_database
from app_model.quakes import load_quakes
from app_model.records import add_record, delete_record, get_columns, update_record

EDITABLE_COLUMNS = ["place", "mag", "depth", "latitude", "longitude"]     # Not id or time
# The number columns and the (lowest, highest) values allowed in them
LIMITS = {"mag": (0.0, 10.0), "depth": (0.0, 800.0), "latitude": (-90.0, 90.0), "longitude": (-180.0, 180.0)}


def show_add_form(conn):
    """Show the Add tab, a form for a new earthquake."""
    with st.form("add_form", clear_on_submit=True):
        place = st.text_input("Place", placeholder="e.g. 10 km N of Tokyo, Japan")
        left, right = st.columns(2)
        # The * splits a (lowest, highest) pair into two separate inputs
        magnitude = left.number_input("Magnitude", *LIMITS["mag"], value=5.0, step=0.1)
        depth = right.number_input("Depth (km)", *LIMITS["depth"], value=10.0)
        latitude = left.number_input("Latitude", *LIMITS["latitude"], value=0.0)
        longitude = right.number_input("Longitude", *LIMITS["longitude"], value=0.0)
        day = left.date_input("Date (UTC)")
        clock = right.time_input("Time (UTC)")
        submitted = st.form_submit_button("Add earthquake")

    if submitted:
        if not place.strip():
            st.error("Please enter a place.")
            return
        quake_time = datetime.combine(day, clock)
        # The keys are the column names in the records table
        values = {"time": quake_time.strftime("%Y-%m-%d %H:%M:%S"), "place": place, "mag": magnitude,
                  "depth": depth, "latitude": latitude, "longitude": longitude}
        if "id" in get_columns(conn): # Older data has no id column
            values["id"] = f"manual-{quake_time:%Y%m%d%H%M%S}"
        add_record(conn, values)
        load_quakes.clear()
        st.success("Earthquake added.")


def show_edit_form(conn):
    """Show the Edit tab, which changes one value in one row."""
    row_id = st.number_input("row_id (shown on the Data page)", min_value=1, step=1, key="edit_id")
    column = st.selectbox("Column to change", EDITABLE_COLUMNS)
    if column in LIMITS:
        new_value = st.number_input("New value", *LIMITS[column], value=0.0, key="edit_number")
    else:
        new_value = st.text_input("New value", key="edit_text")

    if st.button("Save change"):
        if update_record(conn, int(row_id), column, new_value): # Returns how many rows changed, and 0 counts as False
            load_quakes.clear()
            st.success("Updated.")
        else:
            st.error("No earthquake has that row_id.")


def show_delete_form(conn):
    """Show the Delete tab, which removes one row."""
    row_id = st.number_input("row_id of the earthquake to delete", min_value=1, step=1, key="delete_id")
    sure = st.checkbox("Yes, delete it for good")
    if st.button("Delete", disabled=not sure): # Greyed out until the box is ticked
        if delete_record(conn, int(row_id)):
            load_quakes.clear()
            st.success("Deleted.")
        else:
            st.error("No earthquake has that row_id.")


def main():
    st.title("Manage the data")
    st.caption("Running `python load_data.py` again replaces the table, which undoes changes made here.")
    conn = connect_database()
    add_tab, edit_tab, delete_tab = st.tabs(["Add", "Edit", "Delete"])
    with add_tab:
        show_add_form(conn)
    with edit_tab:
        show_edit_form(conn)
    with delete_tab:
        show_delete_form(conn)
    conn.close()


main()
