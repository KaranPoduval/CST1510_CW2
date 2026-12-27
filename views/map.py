"""
views/map.py - a world map of earthquakes with two modes.

Magnitude mode draws a dot for every quake. Bigger and redder means stronger.
Shaking mode draws lines showing how far the shaking of big quakes spread (see app_model/shakemaps.py).

The map is drawn by pydeck, which stacks layers on top of each other. A layer is one set of dots or lines.
"""

from datetime import timedelta

import pandas as pd
import pydeck as pdk
import streamlit as st

from app_model.db import connect_database
from app_model.quakes import WINDOWS, at_least_magnitude, in_time_window, load_quakes, stop_if_empty
from app_model.schema import create_shakemap_table
from app_model.shakemaps import ShakingZones, get_saved_ids, load_from_file, load_shakemap

SMALLEST_MAGNITUDE = 3.5     # The smallest quakes in the data
PIXELS = pdk.types.String("pixels")     # Without String, pydeck thinks "pixels" is the name of a column
BASE_RADIUS = 5              # Dot size in pixels for the smallest quake
GROWTH = 1.6                 # Each +1 magnitude makes the dot 1.6 times bigger
RINGS = [(1.00, 35), (0.55, 80), (0.20, 230)]     # The 3 circles in each dot: (size, opacity out of 255)
HOVER_RING = 0.55            # Only the middle circle reacts to the mouse, so nearby dots don't block each other
MAX_SHAKEMAPS = 50           # Shaking mode only draws the 50 strongest, or the map gets too messy
WORLD_ZOOM = 1.3             # How far to zoom in when showing the whole world
QUAKE_ZOOM = 5               # How far to zoom in on a single quake
TOOLTIP = {"text": "M{mag} - {place}\nDepth {depth} km\n{when}"}     # pydeck fills in the {names} from the dot's row


@st.cache_data # Remembers the result, so the database isn't read again on every rerun
def load_shakemap_ids():
    """Get the ids of every quake that has a ShakeMap saved."""
    conn = connect_database()
    create_shakemap_table(conn) # In case fetch_shakemaps.py hasn't been run yet
    if not get_saved_ids(conn): # Empty table, which happens when the app is deployed
        load_from_file(conn)
    saved_ids = get_saved_ids(conn)
    conn.close()
    return saved_ids


@st.cache_data # Remembers one result for each quake_id
def load_zones(quake_id):
    """Get one quake's shaking zones, or None if it has none saved."""
    conn = connect_database()
    zones = load_shakemap(conn, quake_id)
    conn.close()
    return zones


def dot_colour(magnitude):
    """Pick a dot's [red, green, blue] colour: yellow for small quakes, going to red at M7.5 and above."""
    strength = (magnitude - SMALLEST_MAGNITUDE) / 4 # 0 for M3.5, 1 for M7.5
    strength = min(max(strength, 0), 1) # Keep it between 0 and 1
    green = int(210 * (1 - strength)) # Red + green makes yellow, so taking green away turns it red
    blue = int(40 * (1 - strength))
    return [255, green, blue]


def tooltip_table(quakes):
    """Make a table with only the columns the map needs, tidied up for the box shown when hovering on a dot."""
    table = quakes[["longitude", "latitude", "mag", "depth", "place"]].copy()
    table["mag"] = table["mag"].round(1)
    table["depth"] = table["depth"].round(0)
    table["when"] = quakes["time"].dt.strftime("%d %b %Y %H:%M UTC") # pydeck can't handle dates, so send text
    return table


def quakes_with_lines(quakes):
    """Keep only the quakes that have shaking lines to draw."""
    if "id" not in quakes.columns: # Older data has no id column, so it can't be matched to ShakeMaps
        return quakes.head(0) # An empty table

    saved = quakes[quakes["id"].isin(load_shakemap_ids())]
    ids_with_lines = []
    for quake_id in saved["id"]:
        zones = load_zones(quake_id)
        if zones and zones["features"]: # Very deep quakes can have a ShakeMap with no lines in it
            ids_with_lines.append(quake_id)
    return saved[saved["id"].isin(ids_with_lines)]


def choose_zoom_quake(quakes):
    """Show the "Zoom to" list and return the quake that was picked, or None for the whole world."""
    labels = {None: "Whole world"} # Quake id: the text shown for it in the list
    for _, quake in quakes.iterrows():
        labels[quake["id"]] = f"M{quake['mag']:.1f} - {quake['place']} - {quake['time']:%d %b}"

    # format_func shows the text but the list still returns the id. The key changes when Reset view is
    # pressed, which makes a new list that starts on "Whole world" again.
    picked_id = st.selectbox("Zoom to", list(labels), format_func=labels.get,
                             key=f"zoom_{st.session_state['reset_count']}")
    if picked_id is None:
        return None
    return quakes[quakes["id"] == picked_id].iloc[0] # iloc[0] takes the first (and only) matching row


class EarthquakeMap():
    """The map page. Keeps the quakes, the shaking lines and the zoom choice together, since most methods need them."""
    def __init__(self, quakes):
        self.quakes = quakes.dropna(subset=["time", "mag", "latitude", "longitude"]) # Can't draw a quake without these
        self.zones = ShakingZones() # Starts empty, filled in by shaking_layers
        self.zoom_quake = None # The quake to zoom in on (None = whole world)
        if "reset_count" not in st.session_state: # Goes up by 1 every time Reset view is pressed
            st.session_state["reset_count"] = 0

    def show(self):
        """Draw the whole page: controls, then the map, then the colour key."""
        mode, min_magnitude, days, end_time = self.show_controls()
        visible = in_time_window(self.quakes, end_time, days)
        visible = at_least_magnitude(visible, min_magnitude)

        if mode == "Magnitude":
            layers = self.magnitude_layers(visible)
        else:
            layers = self.shaking_layers(visible)

        self.draw(layers)
        if self.zones.lines: # Only has lines in Shaking mode
            st.markdown(self.zones.legend(), unsafe_allow_html=True) # Lets the legend use HTML for its colours

    def show_controls(self):
        """Show the controls above the map and return what the user picked."""
        left, middle, right = st.columns([1, 2, 2]) # The numbers are the widths of the columns
        mode = left.radio("Show", ["Magnitude", "Shaking"], horizontal=True)
        min_magnitude = middle.slider("Minimum magnitude", 3.5, 10.0, value=4.5, step=0.1)
        window = right.radio("Time window", list(WINDOWS), index=1, horizontal=True) # index=1 starts on "7 days"

        # Uses all the quakes and not the filtered ones, so it still works when the filters match nothing
        first = self.quakes["time"].min().to_pydatetime() # The slider needs normal Python dates, not pandas ones
        last = self.quakes["time"].max().to_pydatetime()
        end_time = st.slider("Go back in time (UTC)", first, last, value=last,
                             step=timedelta(hours=6), format="D MMM YYYY, HH:mm")
        return mode, min_magnitude, WINDOWS[window], pd.Timestamp(end_time)

    def magnitude_layers(self, visible):
        """Build the dots for Magnitude mode. Each dot is 3 see-through circles, which makes it look like it glows."""
        st.caption(f"{len(visible):,} earthquakes. Bigger, redder dots are stronger quakes.")
        dots = tooltip_table(visible)
        dots["radius"] = BASE_RADIUS * GROWTH ** (dots["mag"] - SMALLEST_MAGNITUDE) # ** means "to the power of"
        dots = dots.sort_values("mag", ascending=False) # Big dots get drawn first, so they don't cover small ones

        layers = []
        for size, opacity in RINGS:
            ring = dots.copy()
            ring["colour"] = [dot_colour(magnitude) + [opacity] for magnitude in ring["mag"]]
            layers.append(pdk.Layer(
                "ScatterplotLayer", ring, get_position=["longitude", "latitude"],
                get_radius="radius", radius_scale=size, radius_units=PIXELS, # "radius" and "colour" are columns in ring
                get_fill_color="colour", pickable=(size == HOVER_RING),
                auto_highlight=True, highlight_color=[255, 255, 255, 120], # Lights up the dot under the mouse
            ))
        return layers

    def shaking_layers(self, visible):
        """Build the lines for Shaking mode, plus a white dot where each quake started."""
        quakes = quakes_with_lines(visible)
        if quakes.empty:
            st.caption("None of these quakes have shaking zones saved. "
                       "Try a longer time window, or run `python fetch_shakemaps.py`.")
            return []

        drawn = quakes.sort_values("mag", ascending=False).head(MAX_SHAKEMAPS)
        st.caption(f"Shaking zones of the {len(drawn)} strongest of {len(quakes)} quakes with one. "
                   "White dots mark where each quake started.")
        self.zoom_quake = choose_zoom_quake(drawn)

        for quake_id in drawn.sort_values("mag")["id"]: # Weakest first, so the strongest ends up on top
            self.zones.add(load_zones(quake_id))
        epicentres = pdk.Layer(
            "ScatterplotLayer", tooltip_table(drawn), get_position=["longitude", "latitude"],
            get_radius=3, radius_units=PIXELS,
            get_fill_color=[255, 255, 255, 220], pickable=True,
        )
        return [self.zones.make_layer(), epicentres]

    def draw(self, layers):
        """Draw the map with these layers, plus a button to go back to the starting view."""
        if st.button("Reset view"):
            st.session_state["reset_count"] += 1
            st.rerun() # Start again from the top, so the "Zoom to" list gets reset too

        if self.zoom_quake is None:
            # Streamlit only resets the numbers that are different from last time, so each reset
            # changes all three by a tiny amount that nobody can see
            nudge = st.session_state["reset_count"] * 0.0001
            view = pdk.ViewState(latitude=20 + nudge, longitude=nudge, zoom=WORLD_ZOOM + nudge)
        else:
            view = pdk.ViewState(latitude=float(self.zoom_quake["latitude"]),
                                 longitude=float(self.zoom_quake["longitude"]), zoom=QUAKE_ZOOM)

        flat_view = pdk.View(type="MapView", repeat=True, # Draws the dots on every copy of the world, not just one
                             controller={"dragRotate": False, "touchRotate": False}) # No tilting
        deck = pdk.Deck(layers=layers, map_style="dark", views=[flat_view],
                        initial_view_state=view, tooltip=TOOLTIP)
        st.pydeck_chart(deck, height=600)


def main():
    st.title("Earthquake map")
    quakes = load_quakes()
    stop_if_empty(quakes)
    EarthquakeMap(quakes).show()


main()
