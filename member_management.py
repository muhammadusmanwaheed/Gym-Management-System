import sqlite3

import streamlit as st

from auth import check_password, check_username, hash_password
from database import get_connection


def clean_phone(phone):
    """Remove spaces and dashes from a phone number."""
    return phone.replace(" ", "").replace("-", "")


def check_details(username, full_name, phone, email):
    """Return an error message, or None if the details are valid."""
    error = check_username(username)
    if error:
        return error
    if not full_name:
        return "Full name is required."
    digits = phone.removeprefix("+")
    if not digits.isdigit() or not 7 <= len(digits) <= 15:
        return "Phone needs 7-15 digits."
    if email and ("@" not in email or "." not in email):
        return "Enter a valid email or leave it empty."
    return None


def get_members(search=""):
    """Return members matching the name, username or phone."""
    pattern = f"%{search.strip()}%"
    connection = get_connection()
    try:
        rows = connection.execute(
            "SELECT id, username, full_name, phone, email, created_at "
            "FROM members WHERE full_name LIKE ? OR username LIKE ? "
            "OR phone LIKE ? ORDER BY full_name",
            (pattern, pattern, pattern),
        ).fetchall()
        return [dict(row) for row in rows]  # a list of dictionaries
    finally:
        connection.close()


def run_change(query, values, success_message):
    """Run an insert, update or delete. Return (worked, message)."""
    connection = get_connection()
    try:
        with connection:  # commit, or roll back if there is an error
            connection.execute(query, values)
        return True, success_message
    except sqlite3.IntegrityError:
        return False, "That username, phone or email is already used."
    except sqlite3.Error as error:
        return False, f"Database error: {error}"
    finally:
        connection.close()


def add_member(username, password, full_name, phone, email):
    phone = clean_phone(phone)
    error = (check_details(username, full_name, phone, email)
             or check_password(password))
    if error:
        return False, error
    return run_change(
        "INSERT INTO members (username, password_hash, full_name, phone, email)"
        " VALUES (?, ?, ?, ?, ?)",
        (username, hash_password(password), full_name, phone, email or None),
        "Member added.",
    )


def update_member(member_id, username, full_name, phone, email, new_password):
    phone = clean_phone(phone)
    error = check_details(username, full_name, phone, email)
    if not error and new_password:
        error = check_password(new_password)
    if error:
        return False, error
    new_hash = hash_password(new_password) if new_password else None
    return run_change(
        "UPDATE members SET username = ?, full_name = ?, phone = ?, "
        "email = ?, password_hash = COALESCE(?, password_hash) WHERE id = ?",
        (username, full_name, phone, email or None, new_hash, member_id),
        "Member updated.",
    )


def delete_member(member_id):
    return run_change(
        "DELETE FROM members WHERE id = ?", (member_id,), "Member deleted."
    )


def finish(result):
    """Show an error, or save the success message and reload the page."""
    worked, message = result
    if worked:
        st.session_state["flash"] = message
        st.rerun()
    st.error(message)


def show_member_list():
    search = st.text_input("Search by name, username or phone")
    members = get_members(search)
    if members:
        st.dataframe(members, hide_index=True)
    else:
        st.info("No members found.")


def show_add_form():
    # Changing this number after saving gives us an empty form
    number = st.session_state.get("form_number", 0)
    with st.form(f"add_member_{number}"):
        full_name = st.text_input("Full name", key=f"name_{number}")
        username = st.text_input("Username", key=f"user_{number}")
        password = st.text_input(
            "Password", type="password", key=f"password_{number}"
        )
        phone = st.text_input("Phone", key=f"phone_{number}")
        email = st.text_input("Email (optional)", key=f"email_{number}")
        submitted = st.form_submit_button("Add member", type="primary")

    if submitted:
        result = add_member(
            username.strip(), password, full_name.strip(),
            phone.strip(), email.strip(),
        )
        if result[0]:
            st.session_state["form_number"] = number + 1
        finish(result)


def show_manage_member():
    """View, update or delete one member."""
    members = {member["id"]: member for member in get_members()}
    if not members:
        st.info("Add a member first.")
        return

    member_id = st.selectbox(
        "Choose a member",
        list(members),
        format_func=lambda i: f"{members[i]['full_name']} (ID {i})",
    )
    member = members[member_id]
    st.caption(f"Registered: {member['created_at']}")

    with st.form(f"edit_{member_id}"):
        full_name = st.text_input(
            "Full name", member["full_name"], key=f"edit_name_{member_id}"
        )
        username = st.text_input(
            "Username", member["username"], key=f"edit_user_{member_id}"
        )
        phone = st.text_input(
            "Phone", member["phone"], key=f"edit_phone_{member_id}"
        )
        email = st.text_input(
            "Email (optional)", member["email"] or "",
            key=f"edit_email_{member_id}",
        )
        new_password = st.text_input(
            "New password (leave empty to keep current)",
            type="password", key=f"edit_password_{member_id}",
        )
        submitted = st.form_submit_button("Save changes", type="primary")

    if submitted:
        finish(update_member(
            member_id, username.strip(), full_name.strip(),
            phone.strip(), email.strip(), new_password,
        ))

    st.subheader("Delete member")
    st.warning("This also deletes the member's records and cannot be undone.")
    confirmed = st.checkbox(
        "Yes, delete this member", key=f"confirm_{member_id}"
    )
    if st.button("Delete member", disabled=not confirmed):
        finish(delete_member(member_id))


def show_members_page():
    st.title("Members")
    if "flash" in st.session_state:
        st.success(st.session_state.pop("flash"))

    list_tab, add_tab, manage_tab = st.tabs(
        ["All members", "Add member", "View, edit or delete"]
    )
    with list_tab:
        show_member_list()
    with add_tab:
        show_add_form()
    with manage_tab:
        show_manage_member()