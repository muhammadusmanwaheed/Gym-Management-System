import streamlit as st

from database import get_connection


def show_member_portal():
    """Member pages. A member sees only their own record."""
    if st.session_state.get("role") != "member":
        st.error("Member access only.")
        st.stop()

    connection = get_connection()
    try:
        # The id comes from the login, never from something the user types
        member = connection.execute(
            "SELECT full_name, username, phone FROM members WHERE id = ?",
            (st.session_state["user_id"],),
        ).fetchone()
    finally:
        connection.close()

    if member is None:
        st.session_state.clear()
        st.rerun()

    st.title("My profile")
    st.text(f"Name: {member['full_name']}")
    st.text(f"Username: {member['username']}")
    st.text(f"Phone: {member['phone']}")