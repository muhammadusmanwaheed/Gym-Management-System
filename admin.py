import streamlit as st

from member_management import get_members, show_members_page


def show_admin_portal():
    """Admin pages. Only a logged-in admin may see them."""
    if st.session_state.get("role") != "admin":
        st.error("Admin access only.")
        st.stop()

    page = st.sidebar.radio("Menu", ["Dashboard", "Members"])

    if page == "Members":
        show_members_page()
    else:
        st.title("Admin dashboard")
        st.metric("Total members", len(get_members()), border=True)