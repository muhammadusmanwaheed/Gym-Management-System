import sqlite3
from datetime import date, datetime, timedelta, timezone

import streamlit as st

from database import get_connection
from member_management import finish, get_members
from memberships import get_memberships

# Pakistan time (UTC+5), even if the app runs on a server abroad
GYM_TIMEZONE = timezone(timedelta(hours=5))


def now():
    """Return the gym's current date and time."""
    return datetime.now(GYM_TIMEZONE).replace(tzinfo=None)


def now_text():
    return now().isoformat(sep=" ", timespec="seconds")


def check_in(member_id):
    """Start a visit. Return (worked, message)."""
    connection = get_connection()
    try:
        with connection:
            connection.execute(
                "INSERT INTO attendance (member_id, check_in) VALUES (?, ?)",
                (member_id, now_text()),
            )
        return True, "Checked in."
    except sqlite3.IntegrityError:
        return False, "This member is already checked in."
    finally:
        connection.close()


def check_out(member_id):
    """Close the open visit, if there is one."""
    connection = get_connection()
    try:
        with connection:
            cursor = connection.execute(
                "UPDATE attendance SET check_out = ? "
                "WHERE member_id = ? AND check_out IS NULL",
                (now_text(), member_id),
            )
        if cursor.rowcount == 0:
            return False, "This member has not checked in."
        return True, "Checked out."
    finally:
        connection.close()


def cancel_check_in(member_id):
    """Remove an open visit that was recorded by mistake."""
    connection = get_connection()
    try:
        with connection:
            connection.execute(
                "DELETE FROM attendance "
                "WHERE member_id = ? AND check_out IS NULL",
                (member_id,),
            )
        return True, "Check-in cancelled."
    finally:
        connection.close()


def get_attendance(member_id=None):
    """Return all visits, or only those of one member."""
    connection = get_connection()
    try:
        rows = connection.execute(
            "SELECT m.full_name, a.check_in, a.check_out "
            "FROM attendance a JOIN members m ON m.id = a.member_id "
            "WHERE ? IS NULL OR a.member_id = ? "
            "ORDER BY a.check_in DESC",
            (member_id, member_id),
        ).fetchall()
    finally:
        connection.close()

    records = []
    for row in rows:
        start = datetime.fromisoformat(row["check_in"])
        hours = None  # unknown until the member checks out
        if row["check_out"]:
            end = datetime.fromisoformat(row["check_out"])
            hours = round((end - start).total_seconds() / 3600, 2)
        records.append({
            "Date": start.date().isoformat(),
            "Member": row["full_name"],
            "Check in": row["check_in"][11:],
            "Check out": row["check_out"],
            "Hours": hours,
        })
    return records


def total_hours(records):
    """Add up the hours of completed visits."""
    return round(sum(r["Hours"] or 0 for r in records), 2)


def filter_records(records, prefix):
    """Keep one day (YYYY-MM-DD) or one month (YYYY-MM)."""
    return [r for r in records if r["Date"].startswith(prefix)]


def count_today():
    """Count the different members who checked in today."""
    connection = get_connection()
    try:
        return connection.execute(
            "SELECT COUNT(DISTINCT member_id) FROM attendance "
            "WHERE date(check_in) = ?", (now().date().isoformat(),)
        ).fetchone()[0]
    finally:
        connection.close()


def get_open_visits():
    """Return everyone who has checked in but not checked out."""
    connection = get_connection()
    try:
        rows = connection.execute(
            "SELECT a.member_id, m.full_name, a.check_in "
            "FROM attendance a JOIN members m ON m.id = a.member_id "
            "WHERE a.check_out IS NULL ORDER BY a.check_in"
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        connection.close()


def show_check_in(members, inside_ids):
    """Offer only the members who are not already inside."""
    waiting = [i for i in members if i not in inside_ids]
    if not waiting:
        st.info("All members are currently inside.")
        return

    member_id = st.selectbox(
        "Member to check in", waiting,
        format_func=lambda i: f"{members[i]['full_name']} (ID {i})",
        key="check_in_member",
    )
    statuses = [m["status"] for m in get_memberships(member_id)]
    if "Active" not in statuses:
        st.warning("This member has no active membership.")
    if st.button("Check in", type="primary"):
        finish(check_in(member_id))


def show_active_members(visits):
    """List everyone inside, each with their own buttons."""
    st.subheader(f"Currently inside gym ({len(visits)})")
    if not visits:
        st.info("Nobody is checked in.")

    for visit in visits:
        member_id = visit["member_id"]
        with st.container(border=True):
            details, leave, mistake = st.columns([3, 1, 1])
            details.text(f"{visit['full_name']} (ID {member_id})")
            details.text(f"Checked in: {visit['check_in']}")
            details.text("Status: Checked In")
            if leave.button(
                "Check out", key=f"out_{member_id}", type="primary"
            ):
                finish(check_out(member_id))
            with mistake.popover("Mistake?"):
                if st.button("Cancel check-in", key=f"cancel_{member_id}"):
                    finish(cancel_check_in(member_id))


def show_member_history(members):
    st.subheader("Member history")
    member_id = st.selectbox(
        "Member", list(members),
        format_func=lambda i: f"{members[i]['full_name']} (ID {i})",
        key="history_member",
    )
    records = get_attendance(member_id)
    if records:
        st.dataframe(records, hide_index=True)
    else:
        st.info("No visits yet.")


def show_record_tab():
    members = {m["id"]: m for m in get_members()}
    if not members:
        st.info("Add a member first.")
        return

    visits = get_open_visits()
    show_check_in(members, {v["member_id"] for v in visits})
    show_active_members(visits)
    show_member_history(members)
def show_daily_tab():
    day = st.date_input("Day", now().date(), format="DD/MM/YYYY")
    records = filter_records(get_attendance(), day.isoformat())

    first, second = st.columns(2)
    first.metric("Visits", len(records), border=True)
    second.metric("Total hours", total_hours(records), border=True)

    if records:
        st.dataframe(records, hide_index=True)
    else:
        st.info("No visits on this day.")


def show_monthly_tab():
    chosen = st.date_input(
        "Choose any day in the month", now().date(),
        format="DD/MM/YYYY", key="month_picker",
    )
    month = chosen.strftime("%Y-%m")
    records = filter_records(get_attendance(), month)

    first, second = st.columns(2)
    first.metric("Visits", len(records), border=True)
    second.metric("Total hours", total_hours(records), border=True)

    if not records:
        st.info("No visits in this month.")
        return

    summary = []
    for day in sorted({r["Date"] for r in records}):
        day_records = filter_records(records, day)
        summary.append({
            "Date": day,
            "Visits": len(day_records),
            "Hours": total_hours(day_records),
        })
    st.bar_chart(summary, x="Date", y="Visits")
    st.dataframe(summary, hide_index=True)


def show_attendance_page():
    st.title("Attendance")
    if "flash" in st.session_state:
        st.success(st.session_state.pop("flash"))

    record_tab, daily_tab, monthly_tab = st.tabs(
        ["Check in or out", "Daily summary", "Monthly summary"]
    )
    with record_tab:
        show_record_tab()
    with daily_tab:
        show_daily_tab()
    with monthly_tab:
        show_monthly_tab()


def show_member_attendance(member_id):
    """The member portal view. Only this member's visits are loaded."""
    st.subheader("My attendance")
    records = get_attendance(member_id)
    today = now().date()

    first, second = st.columns(2)
    first.metric(
        "Hours today",
        total_hours(filter_records(records, today.isoformat())),
        border=True,
    )
    second.metric(
        "Hours this month",
        total_hours(filter_records(records, today.strftime("%Y-%m"))),
        border=True,
    )

    if records:
        st.dataframe(records, hide_index=True)
    else:
        st.info("No visits yet.")