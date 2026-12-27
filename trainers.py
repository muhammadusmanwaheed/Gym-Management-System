import sqlite3
from datetime import datetime, time

import streamlit as st

from attendance import now, now_text
from database import get_connection
from member_management import clean_phone, finish
from memberships import run_query


def fetch_all(query, values=()):
    """Run a SELECT and return a list of dictionaries."""
    connection = get_connection()
    try:
        return [dict(row) for row in connection.execute(query, values)]
    finally:
        connection.close()


def get_trainers():
    """Return a dictionary of trainers, using the id as the key."""
    rows = fetch_all("SELECT * FROM trainers ORDER BY full_name")
    return {row["id"]: row for row in rows}


def get_bookings(member_id=None):
    """Return all bookings, or only those of one member."""
    return fetch_all(
        "SELECT b.id, m.full_name AS member, t.full_name AS trainer, "
        "b.session_time, b.status FROM trainer_bookings b "
        "JOIN members m ON m.id = b.member_id "
        "JOIN trainers t ON t.id = b.trainer_id "
        "WHERE ? IS NULL OR b.member_id = ? "
        "ORDER BY b.session_time DESC",
        (member_id, member_id),
    )


def change_booking(query, values, success, failure):
    """Run a booking change. It fails if no row was changed."""
    connection = get_connection()
    try:
        with connection:
            cursor = connection.execute(query, values)
        if cursor.rowcount == 0:
            return False, failure
        return True, success
    except sqlite3.IntegrityError:
        return False, failure
    finally:
        connection.close()


def request_session(member_id, trainer_id, session):
    if session <= now():
        return False, "Choose a time in the future."
    when = session.isoformat(sep=" ", timespec="seconds")
    return change_booking(
        "INSERT INTO trainer_bookings (member_id, trainer_id, session_time) "
        "SELECT ?, id, ? FROM trainers WHERE id = ? AND is_available = 1 "
        "AND NOT EXISTS (SELECT 1 FROM trainer_bookings "
        "WHERE member_id = ? AND status != 'Rejected' "
        "AND abs(strftime('%s', session_time) - strftime('%s', ?)) < 3600)",
        (member_id, when, trainer_id, member_id, when),
        "Request sent.",
        "You already requested this time, or the trainer is unavailable.",
    )


def approve_booking(booking_id):
    return change_booking(
        "UPDATE trainer_bookings SET status = 'Approved' "
        "WHERE id = ? AND status = 'Pending' AND session_time > ? "
        "AND trainer_id IN (SELECT id FROM trainers WHERE is_available = 1) "
        "AND NOT EXISTS (SELECT 1 FROM trainer_bookings AS other "
        "WHERE other.trainer_id = trainer_bookings.trainer_id "
        "AND other.status = 'Approved' "
        "AND abs(strftime('%s', other.session_time) "
        "- strftime('%s', trainer_bookings.session_time)) < 3600)",
        (booking_id, now_text()),
        "Booking approved.",
        "Cannot approve: time has passed, trainer is unavailable or busy.",
    )


def reject_booking(booking_id):
    return change_booking(
        "UPDATE trainer_bookings SET status = 'Rejected' "
        "WHERE id = ? AND status = 'Pending'",
        (booking_id,), "Booking rejected.", "This request is not pending.",
    )


def trainer_form(form_key, trainer):
    """Show a trainer form. Return the values if they are valid."""
    with st.form(form_key):
        name = st.text_input(
            "Full name", trainer["full_name"], key=f"{form_key}_name"
        )
        skill = st.text_input(
            "Specialization", trainer["specialization"],
            key=f"{form_key}_skill",
        )
        phone = st.text_input(
            "Phone", trainer["phone"], key=f"{form_key}_phone"
        )
        available = st.checkbox(
            "Available", bool(trainer["is_available"]),
            key=f"{form_key}_available",
        )
        if st.form_submit_button("Save trainer", type="primary"):
            name, skill = name.strip(), skill.strip()
            phone = clean_phone(phone.strip())
            digits = phone.removeprefix("+")
            if not name or not skill:
                st.error("Name and specialization are required.")
            elif not digits.isdigit() or not 7 <= len(digits) <= 15:
                st.error("Phone needs 7-15 digits.")
            else:
                return name, skill, phone, int(available)
    return None


def show_flash():
    if "flash" in st.session_state:
        st.success(st.session_state.pop("flash"))


def show_trainers_page():
    st.title("Trainers")
    show_flash()
    trainers = get_trainers()

    if trainers:
        st.dataframe(
            [{
                "Name": t["full_name"],
                "Specialization": t["specialization"],
                "Phone": t["phone"],
                "Available": "Yes" if t["is_available"] else "No",
            } for t in trainers.values()],
            hide_index=True,
        )

    st.subheader("Add trainer")
    values = trainer_form("new_trainer", {
        "full_name": "", "specialization": "", "phone": "", "is_available": 1,
    })
    if values:
        finish(run_query(
            "INSERT INTO trainers "
            "(full_name, specialization, phone, is_available) "
            "VALUES (?, ?, ?, ?)",
            values, "Trainer added.", "That phone number is already used.",
        ))

    if not trainers:
        return

    st.subheader("Edit or delete trainer")
    trainer_id = st.selectbox(
        "Trainer", list(trainers),
        format_func=lambda i: f"{trainers[i]['full_name']} (ID {i})",
    )
    values = trainer_form(f"trainer_{trainer_id}", trainers[trainer_id])
    if values:
        finish(run_query(
            "UPDATE trainers SET full_name = ?, specialization = ?, "
            "phone = ?, is_available = ? WHERE id = ?",
            (*values, trainer_id),
            "Trainer updated.", "That phone number is already used.",
        ))

    st.caption("Deleting a trainer also deletes their bookings.")
    confirmed = st.checkbox("Confirm delete", key=f"del_trainer_{trainer_id}")
    if st.button("Delete trainer", disabled=not confirmed):
        finish(run_query(
            "DELETE FROM trainers WHERE id = ?", (trainer_id,),
            "Trainer deleted.", "The trainer could not be deleted.",
        ))


def show_bookings_page():
    st.title("Trainer bookings")
    show_flash()
    bookings = get_bookings()

    st.subheader("Pending requests")
    pending = [b for b in bookings if b["status"] == "Pending"]
    if not pending:
        st.info("No pending requests.")

    for booking in pending:
        with st.container(border=True):
            st.text(f"{booking['member']} with {booking['trainer']}")
            st.text(booking["session_time"])
            approve, reject = st.columns(2)
            if approve.button("Approve", key=f"approve_{booking['id']}"):
                finish(approve_booking(booking["id"]))
            if reject.button("Reject", key=f"reject_{booking['id']}"):
                finish(reject_booking(booking["id"]))

    st.subheader("All bookings")
    if bookings:
        st.dataframe(bookings, hide_index=True)


def show_member_trainers(member_id):
    """Member portal: available trainers and this member's requests."""
    st.subheader("Available trainers")
    show_flash()
    available = {
        i: t for i, t in get_trainers().items() if t["is_available"]
    }

    if not available:
        st.info("No trainers are available right now.")
    else:
        with st.form("request_session"):
            trainer_id = st.selectbox(
                "Trainer", list(available),
                format_func=lambda i: (
                    f"{available[i]['full_name']} "
                    f"({available[i]['specialization']})"
                ),
            )
            day = st.date_input(
                "Date", now().date(), min_value=now().date(),
                format="DD/MM/YYYY",
            )
            start = st.time_input("Time", time(17, 0), step=1800)
            submitted = st.form_submit_button(
                "Request session", type="primary"
            )
        if submitted:
            finish(request_session(
                member_id, trainer_id, datetime.combine(day, start)
            ))

    st.subheader("My bookings")
    bookings = get_bookings(member_id)
    if bookings:
        st.dataframe(
            [{
                "Trainer": b["trainer"],
                "Time": b["session_time"],
                "Status": b["status"],
            } for b in bookings],
            hide_index=True,
        )
    else:
        st.info("No booking requests yet.")