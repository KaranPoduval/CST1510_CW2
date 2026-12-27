"""
views/home.py - the first page after logging in: what has happened most recently.
"""

import streamlit as st

from app_model.quakes import TABLE_COLUMNS, in_time_window, load_quakes, stop_if_empty

LATEST_ROWS = 10             # How many quakes to show in the table


def show_biggest_this_week(quakes):
    """Show the strongest quake from the last 7 days."""
    newest_time = quakes["time"].max() # Count back from the newest quake and not today, in case the data is old
    this_week = in_time_window(quakes, newest_time, 7)
    biggest = this_week.loc[this_week["mag"].idxmax()] # idxmax finds the row with the biggest value, loc gets that row
    st.info(f"**Biggest quake in the last 7 days:** M{biggest['mag']:.1f}, "
            f"{biggest['place']}, on {biggest['time']:%d %B}.", icon="📌")


def show_latest_quakes(quakes):
    """Show a table of the newest quakes."""
    st.subheader("Latest earthquakes")
    newest_first = quakes.sort_values("time", ascending=False)
    st.dataframe(newest_first.head(LATEST_ROWS)[["time", "place", "mag", "depth"]],
                 hide_index=True, column_config=TABLE_COLUMNS)


def show_data_range(quakes):
    """Show how many quakes there are and which dates they cover."""
    first_day = quakes["time"].min()
    last_day = quakes["time"].max()
    st.caption(f"The data holds {len(quakes):,} earthquakes from {first_day:%d %b %Y} to {last_day:%d %b %Y}. "
               "Use the tabs at the top to explore it.")


def main():
    st.title("Earthquake Explorer")
    st.write(f"Hi {st.session_state['username']}, here's what's been happening.")
    quakes = load_quakes()
    stop_if_empty(quakes)

    show_biggest_this_week(quakes)
    show_latest_quakes(quakes)
    show_data_range(quakes)


main()
