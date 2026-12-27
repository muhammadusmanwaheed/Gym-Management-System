import streamlit as st

from attendance import (get_attendance, filter_records, now,
                        show_member_attendance, total_hours)
from database import get_connection
from memberships import get_memberships
from payments import show_member_payments, show_member_reminders
from style import stat_cards
from trainers import show_member_trainers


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

    page = st.sidebar.radio(
        "Menu",
        ["Dashboard", "Profile", "Attendance", "Payments", "Trainers"],
    )
    memberships = get_memberships(member_id)

    if page == "Dashboard":
        st.title(f"Hello, {member['full_name']}!")
        active = [m for m in memberships if m["status"] == "Active"]
        current = (active or memberships[-1:] or [None])[0]
        today = now().date().isoformat()
        records = get_attendance(member_id)
        stat_cards([
            ("👑 Package", current["package"] if current else "None"),
            ("📌 Status", current["status"] if current else "None"),
            ("📅 Expires", current["expiry_date"] if current else "-"),
            ("⏱ Hours today",
             total_hours(filter_records(records, today))),
        ])
        show_member_reminders(member_id)
    elif page == "Profile":
        st.title("My profile")
        st.text(f"Name: {member['full_name']}")
        st.text(f"Username: {member['username']}")
        st.text(f"Phone: {member['phone']}")
        st.subheader("My memberships")
        if memberships:
            st.dataframe(
                [{"Package": m["package"], "Start": m["start_date"],
                  "Expiry": m["expiry_date"], "Status": m["status"]}
                 for m in memberships],
                hide_index=True,
            )
        else:
            st.info("No membership has been assigned yet.")
    elif page == "Attendance":
        show_member_attendance(member_id)
    elif page == "Payments":
        show_member_payments(member_id)
    else:
        show_member_trainers(member_id)