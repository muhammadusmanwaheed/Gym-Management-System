import streamlit as st

from database import get_connection
from memberships import get_memberships
from attendance import show_member_attendance
from trainers import show_member_trainers
from payments import show_member_payments, show_member_reminders
def show_member_portal():
    """Member pages. A member sees only their own record."""
    if st.session_state.get("role") != "member":
        st.error("Member access only.")
        st.stop()

    member_id = st.session_state["user_id"]  # comes from the login
    connection = get_connection()
    try:
        member = connection.execute(
            "SELECT full_name, username, phone FROM members WHERE id = ?",
            (member_id,),
        ).fetchone()
    finally:
        connection.close()

    if member is None:
        st.session_state.clear()
        st.rerun()
    show_member_reminders(member_id)
    st.title("My profile")
    st.text(f"Name: {member['full_name']}")
    st.text(f"Username: {member['username']}")
    st.text(f"Phone: {member['phone']}")

    st.subheader("My memberships")
    memberships = get_memberships(member_id)
    if not memberships:
        st.info("No membership has been assigned yet.")
    for item in memberships:
        with st.container(border=True):
            st.text(f"Package: {item['package']}")
            st.text(f"Start date: {item['start_date']}")
            st.text(f"Expiry date: {item['expiry_date']}")
            st.text(f"Status: {item['status']}")
    show_member_attendance(member_id)
    show_member_trainers(member_id)
    show_member_payments(member_id)