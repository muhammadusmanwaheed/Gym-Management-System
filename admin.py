import streamlit as st

from attendance import show_attendance_page
from dashboard import show_dashboard
from member_management import show_members_page
from memberships import show_memberships_page
from payments import show_payments_page
from trainers import show_bookings_page, show_trainers_page
from reports import show_reports_page
from backup import backup_bytes

def show_backup_page():
    st.title("Backup")
    st.warning("This file holds member details and password hashes. "
               "Keep it private.")
    st.download_button("Download database backup", backup_bytes(),
                       file_name="gym-backup.db")
def show_admin_portal():
    """Admin pages. Only a logged-in admin may see them."""
    if st.session_state.get("role") != "admin":
        st.error("Admin access only.")
        st.stop()

    pages = {
        "Dashboard": show_dashboard,
        "Members": show_members_page,
        "Memberships": show_memberships_page,
        "Attendance": show_attendance_page,
        "Trainers": show_trainers_page,
        "Bookings": show_bookings_page,
        "Payments": show_payments_page,
        "Reports": show_reports_page,
        "Backup": show_backup_page,
    }
    choice = st.sidebar.radio("Menu", list(pages))
    pages[choice]()