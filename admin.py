import streamlit as st

from attendance import count_today, show_attendance_page
from member_management import get_members, show_members_page
from memberships import get_summary, show_memberships_page
from trainers import show_bookings_page, show_trainers_page
from payments import show_payment_overview, show_payments_page
def show_dashboard():
    st.title("Admin dashboard")
    summary = get_summary()

    first, second = st.columns(2)
    first.metric("Total members", len(get_members()), border=True)
    second.metric("Active members", summary["active"], border=True)
    third, fourth = st.columns(2)
    third.metric("Expired members", summary["expired"], border=True)
    fourth.metric("Today's attendance", count_today(), border=True)

    st.subheader("Expiring within 7 days")
    if summary["renewals"]:
        for item in summary["renewals"]:
            st.text(f"{item['full_name']}: {item['expiry_date']}")
    else:
        st.info("No renewals due soon.")
    show_payment_overview()

def show_admin_portal():
    """Admin pages. Only a logged-in admin may see them."""
    if st.session_state.get("role") != "admin":
        st.error("Admin access only.")
        st.stop()

    # A dictionary linking each menu name to its page function
    pages = {
        "Dashboard": show_dashboard,
        "Members": show_members_page,
        "Memberships": show_memberships_page,
        "Attendance": show_attendance_page,
        "Trainers": show_trainers_page,
        "Bookings": show_bookings_page,
        "Payments": show_payments_page,
    }
    choice = st.sidebar.radio("Menu", list(pages))
    pages[choice]()