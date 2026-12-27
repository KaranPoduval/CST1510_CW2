"""
views/dashboard.py - headline numbers and charts about the earthquakes.

The charts show totals (like quakes per day) and not every single quake. Drawing 17,000+ points was really slow.
"""

import streamlit as st

from app_model.quakes import (TABLE_COLUMNS, WINDOWS, at_least_magnitude, in_time_window,
                              load_quakes, region_of, stop_if_empty)

TOP_REGIONS = 10             # How many rows to show in the two tables
SHALLOW_LIMIT = 70           # In km. Quakes are usually grouped as shallow (0-70), intermediate and deep (300+)
DEEP_LIMIT = 300


def show_filters():
    """Show the filters at the top of the page and return the minimum magnitude and number of days."""
    left, right = st.columns(2)
    min_magnitude = left.slider("Minimum magnitude", 3.5, 8.0, value=3.5, step=0.5)
    window = right.radio("Time window", list(WINDOWS), index=4, horizontal=True) # index=4 starts on "1 year"
    return min_magnitude, WINDOWS[window] # Turns the button text into a number of days


def show_headline_numbers(quakes):
    """Show the four numbers across the top."""
    strongest = quakes.loc[quakes["mag"].idxmax()] # idxmax finds the row with the biggest value, loc gets that row
    first, second, third, fourth = st.columns(4)
    first.metric("Earthquakes", f"{len(quakes):,}")
    second.metric(f"Strongest ({region_of(strongest['place'])})", f"M{strongest['mag']:.1f}")
    third.metric("Average magnitude", f"{quakes['mag'].mean():.2f}")
    fourth.metric("Tsunami warnings", int(quakes["tsunami"].sum())) # The column is 1 for yes and 0 for no


def show_quakes_per_day(quakes):
    """Show a line chart with one point per day."""
    st.subheader("Earthquakes per day")
    per_day = quakes.set_index("time").resample("D").size() # "D" groups the quakes by day, size counts each group
    st.line_chart(per_day, x_label="Date", y_label="Earthquakes")


def show_magnitude_spread(quakes):
    """Show a bar chart of how many quakes there were at each magnitude."""
    st.subheader("How strong they were")
    half_magnitude = (quakes["mag"] * 2).round() / 2 # Rounds to the nearest 0.5, so there are fewer bars
    counts = half_magnitude.value_counts().sort_index() # Counts each magnitude, then puts them in order
    st.bar_chart(counts, x_label="Magnitude", y_label="Earthquakes")


def show_depth_groups(quakes):
    """Show how many quakes were shallow, intermediate and deep."""
    st.subheader("How deep they were")
    shallow = (quakes["depth"] < SHALLOW_LIMIT).sum() # True counts as 1, so this counts the matching rows
    deep = (quakes["depth"] > DEEP_LIMIT).sum()
    middle = len(quakes) - shallow - deep
    first, second, third = st.columns(3)
    first.metric(f"Shallow (under {SHALLOW_LIMIT} km)", f"{shallow:,}")
    second.metric(f"Intermediate ({SHALLOW_LIMIT}-{DEEP_LIMIT} km)", f"{middle:,}")
    third.metric(f"Deep (over {DEEP_LIMIT} km)", f"{deep:,}")


def show_top_regions(quakes):
    """Show a table of the regions with the most quakes."""
    st.subheader("Most active regions")
    regions = quakes["place"].apply(region_of) # Runs region_of on every place
    counts = regions.value_counts().head(TOP_REGIONS).reset_index() # reset_index turns the counts into a normal table
    counts.columns = ["Region", "Earthquakes"]
    # Draws each count as a bar, and the busiest region gets a full one
    bar = st.column_config.ProgressColumn("Earthquakes", format="%d", min_value=0,
                                          max_value=int(counts["Earthquakes"].max()))
    st.dataframe(counts, hide_index=True, column_config={"Earthquakes": bar})


def show_strongest_quakes(quakes):
    """Show a table of the strongest quakes."""
    st.subheader("Strongest earthquakes")
    strongest = quakes.sort_values("mag", ascending=False).head(TOP_REGIONS)
    st.dataframe(strongest[["mag", "place", "time", "depth"]], hide_index=True, column_config=TABLE_COLUMNS)


def main():
    st.title("Dashboard")
    quakes = load_quakes()
    stop_if_empty(quakes)

    min_magnitude, days = show_filters()
    latest = quakes["time"].max() # Count back from the newest quake and not today, in case the data is old
    quakes = in_time_window(quakes, latest, days)
    quakes = at_least_magnitude(quakes, min_magnitude)
    if quakes.empty: # Everything below would crash with an empty table
        st.warning("No earthquakes match these filters.")
        st.stop()

    show_headline_numbers(quakes)
    left, right = st.columns(2)
    with left:
        show_quakes_per_day(quakes)
    with right:
        show_magnitude_spread(quakes)
    show_depth_groups(quakes)
    left, right = st.columns(2)
    with left:
        show_top_regions(quakes)
    with right:
        show_strongest_quakes(quakes)


main()
