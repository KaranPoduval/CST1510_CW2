"""
fetch_shakemaps.py - download the shaking zones (ShakeMaps) of big earthquakes into the database.

Run it:  python fetch_shakemaps.py   (safe to run again: quakes already saved are skipped)

Each quake needs two downloads: its detail page, which lists the files USGS has for it, then the
shaking zone file from that list. This takes a few minutes the first time.
"""

import time
from datetime import date, timedelta

from app_model.db import connect_database
from app_model.schema import create_shakemap_table
from app_model.shakemaps import is_saved, save_shakemap, save_to_file
from fetch_data import URL, get_data

# ---- Settings --------------------------------------------------------------------
MIN_MAGNITUDE = 5.5          # Smaller quakes rarely shake a wide area
DAYS_BACK = 365
PAUSE_SECONDS = 0.5          # Wait between downloads, so we don't spam the USGS servers
ZONES_FILE = "download/cont_mmi.json"     # What USGS calls the shaking zone file


# ---- Asking the API --------------------------------------------------------------

def start_date():
    """Get the date DAYS_BACK days ago, as text like '2025-12-19'."""
    first_day = date.today() - timedelta(days=DAYS_BACK)
    return first_day.isoformat()


def find_quakes_with_shakemaps():
    """Ask USGS for every quake that has a ShakeMap. Returns an empty list if it failed."""
    params = {
        "format": "geojson",
        "minmagnitude": MIN_MAGNITUDE,
        "starttime": start_date(),
        "producttype": "shakemap",
        "orderby": "magnitude",         # Biggest first
    }
    reply = get_data(URL, params)
    if reply is None:
        return []
    return reply["features"]


# ---- Finding and downloading one quake's shaking zones -----------------------------

def find_zones_url(detail):
    """Find the link to the shaking zone file in a quake's detail page. None if there isn't one."""
    products = detail["properties"].get("products", {}) # get returns the second value if "products" is missing
    shakemaps = products.get("shakemap", [])
    if not shakemaps:
        return None

    files = shakemaps[0]["contents"] # USGS lists its best ShakeMap first
    zones_file = files.get(ZONES_FILE)
    if zones_file is None:
        return None
    return zones_file["url"]


def download_zones(quake):
    """Download one quake's shaking zones. Returns None if any step failed."""
    detail_url = quake["properties"]["detail"]
    detail = get_data(detail_url, None)
    if detail is None:
        return None

    zones_url = find_zones_url(detail)
    if zones_url is None:
        return None
    return get_data(zones_url, None)


# ---- The main loop ---------------------------------------------------------------

def describe(quake):
    """Make short text for the progress messages, like 'M7.1 East of Hokkaido, Japan'."""
    magnitude = quake["properties"]["mag"]
    place = quake["properties"]["place"]
    return f"M{magnitude} {place}"


def process_quake(conn, quake):
    """Download and save one quake's shaking zones. Returns 'saved', 'skipped' or 'failed'."""
    quake_id = quake["id"]
    if is_saved(conn, quake_id):
        return "skipped"

    zones = download_zones(quake)
    time.sleep(PAUSE_SECONDS)
    if zones is None:
        return "failed"

    save_shakemap(conn, quake_id, zones)
    return "saved"


def main():
    conn = connect_database()
    create_shakemap_table(conn)

    quakes = find_quakes_with_shakemaps()
    print(f"{len(quakes)} quakes of M{MIN_MAGNITUDE}+ since {start_date()} have a ShakeMap.")

    totals = {"saved": 0, "skipped": 0, "failed": 0}
    for number, quake in enumerate(quakes, start=1):
        result = process_quake(conn, quake)
        totals[result] += 1 # result is one of the three keys above
        print(f"[{number}/{len(quakes)}] {result:<7} {describe(quake)}")

    save_to_file(conn)
    conn.close()
    print(f"Done: {totals['saved']} saved, {totals['skipped']} already saved, {totals['failed']} failed.")


if __name__ == "__main__":
    main()
