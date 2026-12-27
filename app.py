import sqlite3

import streamlit as st
from demo_data import load_demo_data

from admin import show_admin_portal
from auth import login, setup_first_admin
from database import init_database
from member import show_member_portal
from style import apply_style
# Branding is kept here so it is easy to change later
APP_NAME = "Gym Management System"
SUBTITLE = "Gym Membership & Attendance Manager"

# Must be the first Streamlit command
st.set_page_config(page_title=APP_NAME, page_icon="🏋️", layout="wide")

apply_style()


def logout():
    """Forget who was logged in."""
    st.session_state.clear()


def show_login_form(role):
    """Show a login form for 'admin' or 'member'."""
    with st.form(f"{role}_login"):
        username = st.text_input("Username", key=f"{role}_username")
        password = st.text_input(
            "Password", type="password", key=f"{role}_password"
        )
        submitted = st.form_submit_button("Log in", type="primary")

    if submitted:
        user_id = login(role, username, password)
        if user_id is None:
            st.error("Incorrect username or password.")
        else:
            st.session_state["role"] = role
            st.session_state["user_id"] = user_id
            st.rerun()


def setup_admin_from_secrets():
    """Create the first admin using the private secrets file."""
    try:
        settings = st.secrets["admin"]
        error = setup_first_admin(settings["username"], settings["password"])
    except (FileNotFoundError, KeyError):
        error = "Admin settings are missing from secrets.toml."
    if error:
        st.warning(error)


try:
    init_database()
    setup_admin_from_secrets()
except sqlite3.Error as error:
    st.error(f"The database could not be set up: {error}")
    st.stop()
try:
    if st.secrets.get("DEMO_MODE", False):
        load_demo_data(st.secrets["DEMO_PASSWORD"])
        st.caption("University demo: sample data only. Records may reset.")
except (FileNotFoundError, KeyError):
    st.warning("Demo settings are missing from secrets.")
    
with st.sidebar:
    st.header(APP_NAME)
    st.caption(SUBTITLE)

role = st.session_state.get("role")

if role is None:
    st.title(APP_NAME)
    st.write(SUBTITLE)
    admin_tab, member_tab = st.tabs(["Admin login", "Member login"])
    with admin_tab:
        show_login_form("admin")
    with member_tab:
        show_login_form("member")
else:
    st.sidebar.button("Log out", on_click=logout)
    if role == "admin":
        show_admin_portal()
    else:
        show_member_portal()