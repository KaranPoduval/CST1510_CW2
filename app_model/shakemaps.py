"""
shakemaps.py - the shaking zones of big earthquakes: saving them, and getting them ready for the map.

A ShakeMap is a USGS file showing how far the shaking spread. It is a list of lines, one for each
level of shaking, a bit like the height lines on a hiking map. Each line can be split into several
pieces, and each piece is a list of [longitude, latitude] points.

fetch_shakemaps.py downloads the files and saves them here, then views/map.py loads and draws them.
"""

import json

import pydeck as pdk
from app_model.db import DB_PATH

TABLE = "shakemaps"
SHAKEMAP_FILE = DB_PATH.parent / "shakemaps.json"
CORNER_SIZE = 0.2            # Each corner area is 20% of the ShakeMap's width and height
# The "" is a filler, so that ROMAN_NUMERALS[4] gives "IV"
ROMAN_NUMERALS = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"]


# ---- The shakemaps table ----------------------------------------------------

def save_shakemap(conn, quake_id, zones):
    """Save one quake's shaking zones, replacing any older copy."""
    zones_as_text = json.dumps(zones) # SQLite can't store a dictionary, so turn it into text first
    cur = conn.cursor()
    cur.execute(f"INSERT OR REPLACE INTO {TABLE} (id, geojson) VALUES (?, ?)", (quake_id, zones_as_text))
    conn.commit()


def is_saved(conn, quake_id):
    """Check if this quake's shaking zones are already in the table."""
    cur = conn.cursor()
    cur.execute(f"SELECT 1 FROM {TABLE} WHERE id = ?", (quake_id,))
    return cur.fetchone() is not None # fetchone gives None when no row matched


def get_saved_ids(conn):
    """Get the ids of every quake with shaking zones saved."""
    cur = conn.cursor()
    cur.execute(f"SELECT id FROM {TABLE}")
    saved_ids = set()
    for row in cur.fetchall():
        saved_ids.add(row[0]) # Each row is a tuple with one value in it, (id,)
    return saved_ids


def load_shakemap(conn, quake_id):
    """Get one quake's shaking zones as a dictionary, or None if it has none saved."""
    cur = conn.cursor()
    cur.execute(f"SELECT geojson FROM {TABLE} WHERE id = ?", (quake_id,))
    row = cur.fetchone()
    if row is None:
        return None
    return json.loads(row[0]) # Turn the text back into a dictionary

def save_to_file(conn):
    """Copy every ShakeMap from the table into shakemaps.json."""
    shakemaps = {} # Quake id: its shaking zones
    for quake_id in get_saved_ids(conn):
        shakemaps[quake_id] = load_shakemap(conn, quake_id)
    with open(SHAKEMAP_FILE, "w") as f:
        json.dump(shakemaps, f)


def load_from_file(conn):
    """Fill the table from shakemaps.json, if the file exists."""
    if SHAKEMAP_FILE.exists():
        with open(SHAKEMAP_FILE) as f:
            shakemaps = json.load(f)
        for quake_id, zones in shakemaps.items():
            save_shakemap(conn, quake_id, zones)
            
# ---- Helpers for the ShakingZones class -------------------------------------

def hex_to_rgb(hex_colour):
    """Turn a colour like '#80ffff' (what USGS gives) into [128, 255, 255] (what pydeck needs)."""
    red = int(hex_colour[1:3], 16) # The 16 means base 16, so "80" becomes 128
    green = int(hex_colour[3:5], 16)
    blue = int(hex_colour[5:7], 16)
    return [red, green, blue]


def level_name(level):
    """Turn a shaking level into Roman numerals: 4.0 -> 'IV', and 4.5 -> 'IV-V'."""
    whole = int(level)
    if level == whole:
        return ROMAN_NUMERALS[whole]
    return f"{ROMAN_NUMERALS[whole]}-{ROMAN_NUMERALS[whole + 1]}"


def box_around(zones):
    """Find the edges of the rectangle that all of one quake's lines fit inside."""
    longitudes = []
    latitudes = []
    for line in zones["features"]:
        for piece in line["geometry"]["coordinates"]:
            for longitude, latitude in piece:
                longitudes.append(longitude)
                latitudes.append(latitude)
    return min(longitudes), max(longitudes), min(latitudes), max(latitudes)


def is_corner_scrap(piece, box):
    """Check if a piece is a leftover arc in the corner of a ShakeMap."""
    # USGS only maps a rectangle around the quake. If a ring is bigger than that rectangle, only its
    # corners fit inside, which leaves odd little arcs on the map that don't look like anything.
    if piece[0] == piece[-1]: # Ends where it starts, so it's a full ring and not a scrap
        return False

    west, east, south, north = box
    corner_width = (east - west) * CORNER_SIZE
    corner_height = (north - south) * CORNER_SIZE
    for longitude, latitude in piece:
        near_side = longitude < west + corner_width or longitude > east - corner_width
        near_top_or_bottom = latitude < south + corner_height or latitude > north - corner_height
        if not (near_side and near_top_or_bottom): # One point outside the corners means it's a real line
            return False
    return True


class ShakingZones():
    """Collects the shaking lines of several quakes so they can be drawn together as one map layer."""
    def __init__(self):
        self.lines = [] # Every line added so far, used by make_layer and legend

    def add(self, zones):
        """Add one quake's lines, leaving out the corner scraps."""
        if zones is None or not zones["features"]: # Very deep quakes can have a ShakeMap with no lines in it
            return
        box = box_around(zones)
        for line in zones["features"]:
            kept_pieces = []
            for piece in line["geometry"]["coordinates"]:
                if not is_corner_scrap(piece, box):
                    kept_pieces.append(piece)
            if kept_pieces:
                self.add_line(line, kept_pieces)

    def add_line(self, line, pieces):
        """Store a new version of the line with only these pieces, and with a colour pydeck can read."""
        properties = line["properties"].copy() # A copy, so the original saved in Streamlit's cache isn't changed
        properties["rgb"] = hex_to_rgb(properties["color"])
        self.lines.append({
            "type": "Feature",
            "geometry": {"type": "MultiLineString", "coordinates": pieces},
            "properties": properties,
        })

    def make_layer(self):
        """Build the pydeck layer that draws every stored line."""
        return pdk.Layer(
            "GeoJsonLayer", {"type": "FeatureCollection", "features": self.lines},
            stroked=True, filled=False, # Draw the lines only, don't colour in the area inside them
            get_line_color="properties.rgb", get_line_width="properties.weight", # Read from each line's own properties
            line_width_units=pdk.types.String("pixels"), line_width_min_pixels=1, line_width_max_pixels=2.5,
        )

    def legend(self):
        """Build the colour key under the map, with each shaking level listed once."""
        colours = {} # Shaking level: colour. A dictionary can't repeat a key, so there are no duplicates
        for line in self.lines:
            colours[line["properties"]["value"]] = line["properties"]["color"]

        keys = [] # &#9644; below is the HTML code for ▬
        for level in sorted(colours):
            keys.append(f'<span style="color:{colours[level]}">&#9644;</span> {level_name(level)}')
        return "**Shaking intensity** (Modified Mercalli scale): " + " &nbsp; ".join(keys)
