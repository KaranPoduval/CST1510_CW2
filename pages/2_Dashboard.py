"""
pages/2_Dashboard.py - Week 11: numbers and charts about the data.
"""

import streamlit as st

from app_model.db import connect_database
from app_model.records import get_all_records
from app_model.session import require_login

import pandas as pd

st.set_page_config(page_title="Dashboard", layout="wide")
require_login()

st.title("Dashboard")
conn = connect_database()
df = get_all_records(conn)
conn.close()

if df.empty:
    st.info("The database is empty. Run `python load_data.py` in the terminal first.")
    st.stop()

# choose what to look at
text_columns = list(df.select_dtypes(exclude="number").columns)
number_columns = [c for c in df.select_dtypes("number").columns if c != "row_id"]

category = st.sidebar.selectbox("Group by (text column)", text_columns)
value = st.sidebar.selectbox("Measure (number column)", number_columns)

# filter
choices = sorted(df[category].dropna().unique())
chosen = st.sidebar.multiselect(f"Show these {category} values", choices, default=choices)
df = df[df[category].isin(chosen)].dropna(subset=[value])

if df.empty:
    st.warning("No rows match these filters.")
    st.stop()

# headline numbers
c1, c2, c3 = st.columns(3)
c1.metric("Rows", len(df))
c2.metric(f"Average {value}", round(df[value].mean(), 2))
c3.metric(f"Highest {value}", df[value].max())

# charts
left, right = st.columns(2)
left.subheader(f"Rows per {category}")
left.bar_chart(df[category].value_counts())
right.subheader(f"Average {value} per {category}")
right.bar_chart(df.groupby(category)[value].mean())

# st.subheader(f"Every row: {value}")
# st.line_chart(df[value].reset_index(drop=True))

st.subheader(f"{value} over time")

plot_df = df.copy()
if pd.api.types.is_numeric_dtype(plot_df["time"]):
    # numbers: assumes milliseconds since 1970
    plot_df["time"] = pd.to_datetime(plot_df["time"], unit="ms")
else:
    plot_df["time"] = pd.to_datetime(plot_df["time"], errors="coerce")

plot_df = plot_df.dropna(subset=["time"]).sort_values("time")

# every event as its own dot
st.scatter_chart(plot_df, x="time", y=value, x_label="Time", y_label=value)

# a cleaner trend: one point per day
period = st.radio("Summarise by", ["Average", "Highest", "Count"], horizontal=True)
method = {"Average": "mean", "Highest": "max", "Count": "count"}[period]
daily = plot_df.set_index("time")[value].resample("D").agg(method)

st.line_chart(daily, x_label="Date", y_label=f"{period} {value}")