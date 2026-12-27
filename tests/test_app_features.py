"""
test_app_features.py - tests for the shaking zones and the shared filters in quakes.py.

Run all the tests:  python -m pytest

Each test runs one piece of the code on a small made-up example. If an assert is False, the test fails.
"""

import pandas as pd

from app_model.db import connect_database
from app_model.quakes import in_time_window, region_of
from app_model.schema import create_shakemap_table, create_user_table
from app_model.shakemaps import ShakingZones, load_shakemap, save_shakemap
from app_model.users import login_user, register_user


def make_zones(*pieces): # The * means it takes any number of pieces
    """A tiny shaking zone file shaped like the real USGS ones. Each piece is a list of [longitude, latitude] points."""
    line = {"type": "Feature",
            "properties": {"value": 4.0, "color": "#80ffff", "weight": 2},
            "geometry": {"type": "MultiLineString", "coordinates": list(pieces)}}
    return {"type": "FeatureCollection", "features": [line]}


RING = [[0, 1], [1, 0], [0, -1], [-1, 0], [0, 1]]            # A closed ring, so a real shaking line
CORNER_ARC = [[9.8, 10], [9.9, 9.9], [10, 9.8]]               # A scrap in the top-right corner
FAR_CORNER = [[-10, -10], [-9.9, -9.9]]                       # Stretches the area to run from -10 to 10


# ---- ShakingZones (app_model/shakemaps.py) ----------------------------------------------

def test_corner_scrap_is_removed():
    """Scraps in the corners are thrown away, real rings are kept."""
    zones = ShakingZones()
    zones.add(make_zones(RING, CORNER_ARC, FAR_CORNER))
    kept_pieces = zones.lines[0]["geometry"]["coordinates"]
    assert RING in kept_pieces
    assert CORNER_ARC not in kept_pieces


def test_small_broken_ring_is_kept():
    """A real bug: small rings can come in short pieces, and an earlier rule removed them because they were short."""
    top_half = [[1, 0], [0, 1], [-1, 0]]
    bottom_half = [[-1, 0], [0, -1], [1, 0]]
    zones = ShakingZones()
    zones.add(make_zones(top_half, bottom_half))
    assert len(zones.lines[0]["geometry"]["coordinates"]) == 2


def test_empty_shakemap_adds_nothing():
    """Very deep quakes can have a ShakeMap with no lines, which must not crash add()."""
    zones = ShakingZones()
    zones.add({"type": "FeatureCollection", "features": []})
    assert zones.lines == []


def test_colour_is_converted_for_pydeck():
    """USGS gives colours as '#80ffff', but pydeck needs [red, green, blue] numbers."""
    zones = ShakingZones()
    zones.add(make_zones(RING))
    assert zones.lines[0]["properties"]["rgb"] == [128, 255, 255]


# ---- the shakemaps table ------------------------------------------------------------------

def test_shakemap_is_saved_and_loaded(tmp_path):
    """Loading gives back exactly what was saved, or None for an id that was never saved."""
    conn = connect_database(tmp_path / "test.db")       # A temporary folder, so the real database is safe
    create_shakemap_table(conn)
    save_shakemap(conn, "us123", make_zones(RING))
    assert load_shakemap(conn, "us123") == make_zones(RING)
    assert load_shakemap(conn, "not-saved") is None


# ---- users.py -------------------------------------------------------------------------------

def test_long_password_does_not_crash(tmp_path):
    """A real bug: bcrypt gives an error for passwords over 72 bytes, which used to crash the login page."""
    conn = connect_database(tmp_path / "test.db")
    create_user_table(conn)
    register_user(conn, "anna", "longenough1")
    assert register_user(conn, "ben", "a" * 80)[0] is False
    assert login_user(conn, "anna", "a" * 80)[0] is False


# ---- quakes.py ------------------------------------------------------------------------------

def test_region_is_the_last_part_of_the_place():
    """Checks a normal place, a place with no comma, and a missing place."""
    assert region_of("62 km E of Port Alsworth, Alaska") == "Alaska"
    assert region_of("central Mid-Atlantic Ridge") == "central Mid-Atlantic Ridge"
    assert region_of(None) == "Unknown"


def test_time_window_keeps_only_recent_quakes():
    """1 December is more than 7 days before 22 December, so it must be left out."""
    quakes = pd.DataFrame({"time": pd.to_datetime(["2026-12-01", "2026-12-20", "2026-12-22"])})
    recent = in_time_window(quakes, pd.Timestamp("2026-12-22"), days=7)
    assert len(recent) == 2
