import sqlite3
from datetime import date

import streamlit as st

from database import get_connection
from member_management import finish, get_members
from reminders import gym_today

CURRENCY = "Rs"
FIRST_DATE = date(2000, 1, 1)
LAST_DATE = date(2100, 12, 31)


def run_query(query, values, success, failure):
    """Run an insert, update or delete. Return (worked, message)."""
    connection = get_connection()
    try:
        with connection:
            connection.execute(query, values)
        return True, success
    except sqlite3.IntegrityError:
        return False, failure
    finally:
        connection.close()


def get_packages():
    """Return a dictionary of packages, using the id as the key."""
    connection = get_connection()
    try:
        rows = connection.execute("SELECT * FROM packages ORDER BY name")
        return {row["id"]: dict(row) for row in rows}
    finally:
        connection.close()


def get_status(start_date, expiry_date):
    """Compare today with the dates. The expiry day is still active."""
    today = gym_today().isoformat()
    if today < start_date:
        return "Upcoming"
    if today > expiry_date:
        return "Expired"
    return "Active"


def get_memberships(member_id=None):
    """Return all memberships, or only those of one member."""
    connection = get_connection()
    try:
        rows = connection.execute(
            "SELECT ms.id, ms.member_id, ms.package_id, m.full_name, "
            "p.name AS package, ms.start_date, ms.expiry_date "
            "FROM memberships ms "
            "JOIN members m ON m.id = ms.member_id "
            "JOIN packages p ON p.id = ms.package_id "
            "WHERE ? IS NULL OR ms.member_id = ? "
            "ORDER BY ms.start_date",
            (member_id, member_id),
        ).fetchall()
    finally:
        connection.close()

    memberships = [dict(row) for row in rows]
    for item in memberships:
        item["status"] = get_status(item["start_date"], item["expiry_date"])
    return memberships


def get_summary():
    """Count active, expired and soon-to-expire members."""
    memberships = get_memberships()
    active = {m["member_id"] for m in memberships if m["status"] == "Active"}
    renewed = {m["member_id"] for m in memberships if m["status"] == "Upcoming"}
    expired = {m["member_id"] for m in memberships if m["status"] == "Expired"}

    renewals = []
    for item in memberships:
        days_left = (date.fromisoformat(item["expiry_date"]) - gym_today()).days
        if (item["status"] == "Active" and days_left <= 7
                and item["member_id"] not in renewed):
            renewals.append(item)

    return {
        "active": len(active),
        "expired": len(expired - active - renewed),  # sets remove renewals
        "renewals": renewals,
    }


def save_membership(member_id, package_id, start, expiry, membership_id=None):
    """Add a membership, or update it if membership_id is given."""
    if start is None or expiry is None:
        return False, "Choose both dates."
    if expiry < start:
        return False, "Expiry date cannot be before the start date."

    start_text, expiry_text = start.isoformat(), expiry.isoformat()
    connection = get_connection()
    try:
        with connection:
            overlap = connection.execute(
                "SELECT id FROM memberships WHERE member_id = ? "
                "AND id IS NOT ? AND start_date <= ? AND expiry_date >= ?",
                (member_id, membership_id, expiry_text, start_text),
            ).fetchone()
            if overlap:
                return False, "These dates overlap another membership."

            if membership_id is None:
                connection.execute(
                    "INSERT INTO memberships "
                    "(member_id, package_id, start_date, expiry_date) "
                    "VALUES (?, ?, ?, ?)",
                    (member_id, package_id, start_text, expiry_text),
                )
            else:
                connection.execute(
                    "UPDATE memberships SET package_id = ?, start_date = ?, "
                    "expiry_date = ? WHERE id = ?",
                    (package_id, start_text, expiry_text, membership_id),
                )
        return True, "Membership saved."
    except sqlite3.IntegrityError:
        return False, "The membership could not be saved."
    finally:
        connection.close()


def package_form(form_key, package):
    """Show a package form. Return the values when it is submitted."""
    with st.form(form_key):
        name = st.text_input(
            "Package name", package["name"], key=f"{form_key}_name"
        )
        days = st.number_input(
            "Duration (days)", min_value=1, step=1,
            value=package["duration_days"], key=f"{form_key}_days",
        )
        price = st.number_input(
            f"Price ({CURRENCY})", min_value=0.0, step=100.0,
            value=float(package["price"]), key=f"{form_key}_price",
        )
        if st.form_submit_button("Save package", type="primary"):
            if not name.strip():
                st.error("Package name is required.")
            else:
                return name.strip(), days, price
    return None


def show_packages():
    packages = get_packages()
    if packages:
        st.dataframe(list(packages.values()), hide_index=True)

    st.subheader("Add package")
    values = package_form(
        "new_package", {"name": "", "duration_days": 30, "price": 0}
    )
    if values:
        finish(run_query(
            "INSERT INTO packages (name, duration_days, price) "
            "VALUES (?, ?, ?)",
            values, "Package added.", "That package name already exists.",
        ))

    if not packages:
        return

    st.subheader("Edit or delete package")
    package_id = st.selectbox(
        "Package", list(packages),
        format_func=lambda i: packages[i]["name"],
    )
    values = package_form(f"package_{package_id}", packages[package_id])
    if values:
        finish(run_query(
            "UPDATE packages SET name = ?, duration_days = ?, price = ? "
            "WHERE id = ?",
            (*values, package_id),
            "Package updated.", "That package name already exists.",
        ))

    confirmed = st.checkbox("Confirm delete", key=f"del_package_{package_id}")
    if st.button("Delete package", disabled=not confirmed):
        finish(run_query(
            "DELETE FROM packages WHERE id = ?", (package_id,),
            "Package deleted.",
            "This package is assigned to members and cannot be deleted.",
        ))


def membership_fields(form_key, packages, package_id, start, expiry):
    """Show the package and date inputs."""
    ids = list(packages)
    chosen = st.selectbox(
        "Package", ids,
        index=ids.index(package_id) if package_id else 0,
        format_func=lambda i: packages[i]["name"],
        key=f"{form_key}_package",
    )
    new_start = st.date_input(
        "Start date", start, FIRST_DATE, LAST_DATE,
        format="DD/MM/YYYY", key=f"{form_key}_start",
    )
    new_expiry = st.date_input(
        "Expiry date", expiry, FIRST_DATE, LAST_DATE,
        format="DD/MM/YYYY", key=f"{form_key}_expiry",
    )
    return chosen, new_start, new_expiry


def show_assign():
    members = {m["id"]: m for m in get_members()}
    packages = get_packages()
    if not members or not packages:
        st.info("Add at least one member and one package first.")
        return

    with st.form("assign"):
        member_id = st.selectbox(
            "Member", list(members),
            format_func=lambda i: f"{members[i]['full_name']} (ID {i})",
        )
        values = membership_fields(
            "assign", packages, None, gym_today(), None
        )
        submitted = st.form_submit_button("Assign membership", type="primary")

    if submitted:
        finish(save_membership(member_id, *values))


def show_records():
    memberships = get_memberships()
    if not memberships:
        st.info("No memberships yet.")
        return

    columns = ("full_name", "package", "start_date", "expiry_date", "status")
    st.dataframe(
        [{name: item[name] for name in columns} for item in memberships],
        hide_index=True,
    )

    records = {item["id"]: item for item in memberships}
    record_id = st.selectbox(
        "Membership to edit", list(records),
        format_func=lambda i: (
            f"{records[i]['full_name']}, from {records[i]['start_date']}"
        ),
    )
    item = records[record_id]
    key = f"membership_{record_id}"
    with st.form(key):
        values = membership_fields(
            key, get_packages(), item["package_id"],
            date.fromisoformat(item["start_date"]),
            date.fromisoformat(item["expiry_date"]),
        )
        submitted = st.form_submit_button("Save changes", type="primary")

    if submitted:
        finish(save_membership(item["member_id"], *values, record_id))

    st.caption("Deleting a membership also deletes its payment records.")
    confirmed = st.checkbox("Confirm delete", key=f"del_{key}")
    if st.button("Delete membership", disabled=not confirmed):
        finish(run_query(
            "DELETE FROM memberships WHERE id = ?", (record_id,),
            "Membership deleted.", "The membership could not be deleted.",
        ))


def show_memberships_page():
    st.title("Memberships")
    if "flash" in st.session_state:
        st.success(st.session_state.pop("flash"))

    packages_tab, assign_tab, records_tab = st.tabs(
        ["Packages", "Assign membership", "All memberships"]
    )
    with packages_tab:
        show_packages()
    with assign_tab:
        show_assign()
    with records_tab:
        show_records()