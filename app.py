# import streamlit as st

# # Branding is kept here so it is easy to change later
# APP_NAME = "Gym Management System"
# SUBTITLE = "Gym Membership & Attendance Manager"

# # Must be the first Streamlit command
# st.set_page_config(page_title=APP_NAME, page_icon="🏋️", layout="wide")


# def show_sidebar():
#     """Show the app name in the sidebar."""
#     with st.sidebar:
#         st.header(APP_NAME)
#         st.caption(SUBTITLE)


# def show_home():
#     """Show the welcome screen with the two portals."""
#     st.title(APP_NAME)
#     st.write(SUBTITLE)

#     # Two columns on a computer, stacked on a phone
#     admin_column, member_column = st.columns(2)

#     with admin_column:
#         with st.container(border=True):
#             st.subheader(":material/shield_person: Admin portal")
#             st.write("Manage members, attendance, trainers and payments.")

#     with member_column:
#         with st.container(border=True):
#             st.subheader(":material/person: Member portal")
#             st.write("View your membership, attendance and bookings.")

#     st.info("Login will be added in Stage 4.")


# show_sidebar()
# show_home()

import sqlite3

import streamlit as st

from database import init_database

# Branding is kept here so it is easy to change later
APP_NAME = "Gym Management System"
SUBTITLE = "Gym Membership & Attendance Manager"

# Must be the first Streamlit command
st.set_page_config(page_title=APP_NAME, page_icon="🏋️", layout="wide")


def show_sidebar():
    """Show the app name in the sidebar."""
    with st.sidebar:
        st.header(APP_NAME)
        st.caption(SUBTITLE)


def show_home():
    """Show the welcome screen with the two portals."""
    st.title(APP_NAME)
    st.write(SUBTITLE)

    # Two columns on a computer, stacked on a phone
    admin_column, member_column = st.columns(2)

    with admin_column:
        with st.container(border=True):
            st.subheader(":material/shield_person: Admin portal")
            st.write("Manage members, attendance, trainers and payments.")

    with member_column:
        with st.container(border=True):
            st.subheader(":material/person: Member portal")
            st.write("View your membership, attendance and bookings.")

    st.info("Login will be added in Stage 4.")


try:
    init_database()
except sqlite3.Error as error:
    st.error(f"The database could not be set up: {error}")
    st.stop()

show_sidebar()
show_home()