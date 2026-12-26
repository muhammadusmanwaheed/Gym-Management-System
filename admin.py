import streamlit as st


def show_admin_portal():
    """Admin pages. Only a logged-in admin may see them."""
    if st.session_state.get("role") != "admin":
        st.error("Admin access only.")
        st.stop()

    st.title("Admin dashboard")
    st.success("You are logged in as an admin.")