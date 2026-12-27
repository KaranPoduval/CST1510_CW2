"""
views/data.py - search, filter, sort and download the earthquake table.
"""

import streamlit as st

from app_model.quakes import TABLE_COLUMNS, load_quakes, stop_if_empty

# Text in the Sort box: (column to sort by, ascending or not)
SORT_CHOICES = {"Newest first": ("time", False), "Strongest first": ("mag", False),
                "Deepest first": ("depth", False)}


def show_filters():
    """Show the filters at the top of the page and return what the user picked."""
    left, middle, right = st.columns([2, 2, 1]) # The numbers are the widths of the columns
    place_text = left.text_input("Place contains", placeholder="e.g. Japan or Alaska")
    # Giving value two numbers makes a slider with two handles, and it returns both as a tuple
    magnitude_range = middle.slider("Magnitude", 0.0, 10.0, value=(0.0, 10.0), step=0.1)
    sort_choice = right.selectbox("Sort", list(SORT_CHOICES))
    return place_text, magnitude_range, sort_choice


def filter_by_place(quakes, place_text):
    """Keep only the quakes whose place contains the typed text."""
    if not place_text:
        return quakes
    # case=False ignores capitals, na=False counts a missing place as not a match
    matches = quakes["place"].str.contains(place_text, case=False, na=False)
    return quakes[matches]


def filter_by_magnitude(quakes, magnitude_range):
    """Keep only the quakes between the two magnitudes on the slider."""
    low, high = magnitude_range
    in_range = (quakes["mag"] >= low) & (quakes["mag"] <= high)
    return quakes[in_range]


def sort_quakes(quakes, sort_choice):
    """Sort the table using the option picked in the Sort box."""
    column, ascending = SORT_CHOICES[sort_choice]
    return quakes.sort_values(column, ascending=ascending)


def main():
    st.title("Data")
    quakes = load_quakes()
    stop_if_empty(quakes)
    total = len(quakes)

    # The table goes through each filter one after the other
    place_text, magnitude_range, sort_choice = show_filters()
    quakes = filter_by_place(quakes, place_text)
    quakes = filter_by_magnitude(quakes, magnitude_range)
    quakes = sort_quakes(quakes, sort_choice)

    st.caption(f"Showing {len(quakes):,} of {total:,} earthquakes. "
               "The row_id column is what the Manage page asks for.")
    st.dataframe(quakes, hide_index=True, column_config=TABLE_COLUMNS)
    st.download_button("Download these rows as CSV", quakes.to_csv(index=False),
                       file_name="earthquakes.csv", mime="text/csv")


main()
