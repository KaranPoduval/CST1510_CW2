"""
session.py - remembers who is logged in, using st.session_state (which survives reruns).
"""

import streamlit as st


def init_session():
    """Make sure the three login values exist. main.py calls this at the start of every rerun."""
    if "logged_in" not in st.session_state:
        st.session_state["logged_in"] = False
        st.session_state["username"] = ""
        st.session_state["role"] = ""


def log_in(username, role):
    """Remember this user, which makes main.py show the logged-in pages."""
    st.session_state["logged_in"] = True
    st.session_state["username"] = username
    st.session_state["role"] = role


def log_out():
    """Forget the user, which makes main.py go back to the login page."""
    st.session_state["chat"] = [] # So the next user can't read this user's AI chat
    st.session_state["logged_in"] = False
    st.session_state["username"] = ""
    st.session_state["role"] = ""
