"""
main.py - the start of the app. Run it:  streamlit run main.py

Streamlit reruns this whole file every time the user clicks or changes something. Normal variables get
lost on a rerun, so anything worth remembering (like who is logged in) goes in st.session_state.
"""

import streamlit as st

from app_model.db import connect_database
from app_model.schema import create_user_table
from app_model.session import init_session, log_in, log_out
from app_model.users import get_user, login_user, register_user

st.set_page_config(page_title="Earthquake Explorer", page_icon="🌍", layout="wide")


def show_login_form(conn):
    """Show the Log in tab and log the user in if their details are right."""
    with st.form("login_form"): # Nothing is sent until the form's button is pressed
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Log in")

    if submitted:
        ok, message = login_user(conn, username, password)
        if ok:
            user = get_user(conn, username.strip()) # A tuple: (id, username, password_hash, role)
            log_in(user[1], user[3])
            st.rerun() # Start again from the top, now as a logged-in user
        else:
            st.error(message)


def show_register_form(conn):
    """Show the Register tab and create the user if everything is filled in properly."""
    with st.form("register_form"):
        username = st.text_input("Choose a username")
        password = st.text_input("Choose a password (8+ characters)", type="password")
        confirm = st.text_input("Confirm password", type="password")
        submitted = st.form_submit_button("Register")

    if submitted:
        if password != confirm:
            st.error("The two passwords do not match.")
            return
        ok, message = register_user(conn, username, password) # Hashes the password before saving it
        if ok:
            st.success(message)
        else:
            st.error(message)


def login_page():
    """Show the only page a logged-out user can get to."""
    _, middle, _ = st.columns([1, 2, 1]) # The two empty columns keep the form in the centre
    with middle:
        st.title("🌍 Earthquake Explorer")
        st.write("Log in or register to explore a year of USGS earthquake data.")

        conn = connect_database()
        create_user_table(conn)

        login_tab, register_tab = st.tabs(["Log in", "Register"])
        with login_tab:
            show_login_form(conn)
        with register_tab:
            show_register_form(conn)
        conn.close()


def logout_page():
    """Log the user out as soon as they open the Log out tab."""
    log_out()
    st.rerun()


def logged_in_pages():
    """Return the tabs shown once logged in. Each one runs a file from the views folder."""
    return [
        st.Page("views/home.py", title="Home", icon="🏠", default=True),
        st.Page("views/dashboard.py", title="Dashboard", icon="📊"),
        st.Page("views/map.py", title="Map", icon="🗺️"),
        st.Page("views/data.py", title="Data", icon="📋"),
        st.Page("views/manage.py", title="Manage", icon="🛠️"),
        st.Page("views/ask_ai.py", title="Ask AI", icon="💬"),
        st.Page(logout_page, title="Log out", icon="🚪"), # Runs the function above instead of a file
    ]


def main():
    """Choose which pages exist, then run the one the user has open."""
    init_session()

    # This is what protects the app. If you're logged out, the other pages are never even added
    if st.session_state["logged_in"]:
        pages = logged_in_pages()
    else:
        pages = [st.Page(login_page, title="Log in")]

    st.navigation(pages, position="top").run()


main()
