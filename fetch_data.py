"""
fetch_data.py - download earthquakes from the USGS API and save them in DATA/raw.csv.

Run it:  python fetch_data.py   (then run load_data.py to copy the CSV into the database)
"""

from pathlib import Path
import pandas as pd
import requests

# ---- Settings ------------------------------------------------------------

URL = "https://earthquake.usgs.gov/fdsnws/event/1/query"
PARAMS = {
    "format": "geojson",
    "minmagnitude": 3.5,       # Skip the thousands of tiny quakes nobody feels
    "orderby": "time",         # Newest first
    "starttime": "2026-01-01"
}
RECORDS_KEY = "features"       # USGS puts the list of quakes under "features"

# Name USGS uses: name used in this app
RENAME = {
    "properties_time": "time",
    "properties_place": "place",
    "properties_mag": "mag",
    "properties_magType": "mag_type",
    "properties_sig": "sig",
    "properties_tsunami": "tsunami",
    "properties_alert": "alert",
    "properties_status": "status",
    "geometry_coordinates": "coordinates",
}
KEEP = ["id", "time", "place", "mag", "mag_type", "latitude", "longitude",
        "depth", "sig", "tsunami", "alert", "status"]

MUST_HAVE = ["time", "mag", "latitude", "longitude"]      # Rows missing any of these get dropped

RAW_FILE = Path(__file__).parent / "DATA" / "raw.csv"


def get_data(url, params):
    """Ask the API for data. Returns the JSON reply, or None if something went wrong."""
    try:
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status() # Turns replies like 404 (not found) into an error
        return response.json()
    except requests.RequestException as error:
        print("Could not get the data:", error)
        return None


def make_table(data, records_key):
    """Turn the JSON reply into a pandas table."""
    records = data[records_key] if records_key else data
    return pd.json_normalize(records, sep="_") # Flattens nested data, so properties -> mag becomes properties_mag


def tidy_data(df):
    """Rename the columns, keep the useful ones and drop incomplete rows."""
    df = df.rename(columns=RENAME)
    # The position comes as one list, so split it into three columns
    df[["longitude", "latitude", "depth"]] = pd.DataFrame(df["coordinates"].tolist(), index=df.index)
    df["time"] = pd.to_datetime(df["time"], unit="ms") # USGS gives the time as milliseconds since 1970
    df = df[KEEP]
    df = df.dropna(subset=MUST_HAVE)
    return df


def merge_with_old(new, path):
    """Combine this fetch with the CSV from earlier fetches, one row per quake id."""
    if path.exists():
        old = pd.read_csv(path, parse_dates=["time"])
        new = pd.concat([old, new]).drop_duplicates("id", keep="last") # Keeps the newer version of each quake
    return new.sort_values("time", ascending=False)


def save_data(df, path):
    """Save the table as a CSV file."""
    path.parent.mkdir(exist_ok=True)
    df.to_csv(path, index=False)
    print(f"Saved {len(df)} rows to {path}")


if __name__ == "__main__":
    data = get_data(URL, PARAMS)
    if data is not None:
        table = make_table(data, RECORDS_KEY)
        table = tidy_data(table)
        table = merge_with_old(table, RAW_FILE)
        print(table.head())
        save_data(table, RAW_FILE)

