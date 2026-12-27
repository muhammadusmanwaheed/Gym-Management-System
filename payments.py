import streamlit as st

from attendance import now
from database import get_connection
from member_management import finish
from memberships import CURRENCY, get_memberships, get_packages, run_query
from reminders import generate_reminders, get_todays_reminders


def get_payments(member_id=None):
    """Return all payments, or only those of one member."""
    connection = get_connection()
    try:
        rows = connection.execute(
            "SELECT p.id, m.full_name, pk.name AS package, p.amount, "
            "p.due_date, p.paid_date, p.status "
            "FROM payments p "
            "JOIN memberships ms ON ms.id = p.membership_id "
            "JOIN members m ON m.id = ms.member_id "
            "JOIN packages pk ON pk.id = ms.package_id "
            "WHERE ? IS NULL OR ms.member_id = ? "
            "ORDER BY p.due_date DESC",
            (member_id, member_id),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        connection.close()


def total_amount(payments, status):
    return sum(p["amount"] for p in payments if p["status"] == status)


def show_totals(payments):
    first, second = st.columns(2)
    first.metric(
        "Total collected",
        f"{CURRENCY} {total_amount(payments, 'Paid'):,.0f}", border=True,
    )
    second.metric(
        "Pending payments",
        f"{CURRENCY} {total_amount(payments, 'Unpaid'):,.0f}", border=True,
    )


def show_table(payments):
    if not payments:
        st.info("No payment records yet.")
        return
    st.dataframe(
        [{
            "Member": p["full_name"],
            "Package": p["package"],
            "Amount": p["amount"],
            "Due date": p["due_date"],
            "Paid date": p["paid_date"],
            "Status": p["status"],
        } for p in payments],
        hide_index=True,
    )


def describe(payment):
    return (f"{payment['full_name']}: {CURRENCY} {payment['amount']:,.0f}, "
            f"due {payment['due_date']}")


def show_add_payment():
    memberships = {m["id"]: m for m in get_memberships()}
    if not memberships:
        st.info("Assign a membership first.")
        return

    # Outside the form so the suggested amount updates with the choice
    membership_id = st.selectbox(
        "Membership", list(memberships),
        format_func=lambda i: (
            f"{memberships[i]['full_name']}: {memberships[i]['package']}, "
            f"from {memberships[i]['start_date']}"
        ),
    )
    price = get_packages()[memberships[membership_id]["package_id"]]["price"]
    today = now().date()

    with st.form(f"payment_{membership_id}"):
        amount = st.number_input(
            f"Amount ({CURRENCY})", min_value=0.0, value=float(price),
            step=100.0, key=f"amount_{membership_id}",
        )
        due = st.date_input("Due date", today, format="DD/MM/YYYY")
        status = st.radio("Status", ["Unpaid", "Paid"], horizontal=True)
        paid = st.date_input(
            "Payment date (used only if Paid)", today,
            max_value=today, format="DD/MM/YYYY",
        )
        submitted = st.form_submit_button("Save payment", type="primary")

    if submitted:
        if amount <= 0:
            st.error("Amount must be more than zero.")
            return
        paid_text = paid.isoformat() if status == "Paid" else None
        finish(run_query(
            "INSERT INTO payments "
            "(membership_id, amount, due_date, paid_date, status) "
            "VALUES (?, ?, ?, ?, ?)",
            (membership_id, amount, due.isoformat(), paid_text, status),
            "Payment saved.",
            "This membership already has a payment with that due date.",
        ))


def show_update_payment(payments):
    if not payments:
        st.info("No payment records yet.")
        return
    records = {p["id"]: p for p in payments}
    payment_id = st.selectbox(
        "Payment record", list(records),
        format_func=lambda i: f"{describe(records[i])} ({records[i]['status']})",
    )

    if records[payment_id]["status"] == "Unpaid":
        today = now().date()
        paid = st.date_input(
            "Payment date", today, max_value=today,
            format="DD/MM/YYYY", key=f"paid_{payment_id}",
        )
        if st.button("Mark as paid", type="primary"):
            finish(run_query(
                "UPDATE payments SET status = 'Paid', paid_date = ? "
                "WHERE id = ?",
                (paid.isoformat(), payment_id),
                "Payment marked as paid.", "Could not update the payment.",
            ))

    confirmed = st.checkbox(
        "This record was a mistake", key=f"del_payment_{payment_id}"
    )
    if st.button("Delete record", disabled=not confirmed):
        finish(run_query(
            "DELETE FROM payments WHERE id = ?", (payment_id,),
            "Payment deleted.", "Could not delete the payment.",
        ))


def show_payments_page():
    st.title("Payments")
    if "flash" in st.session_state:
        st.success(st.session_state.pop("flash"))

    payments = get_payments()
    show_totals(payments)

    add_tab, update_tab, history_tab = st.tabs(
        ["Record payment", "Update payment", "History"]
    )
    with add_tab:
        show_add_payment()
    with update_tab:
        show_update_payment(payments)
    with history_tab:
        names = sorted({p["full_name"] for p in payments})
        name = st.selectbox("Show payments for", ["All members"] + names)
        show_table([
            p for p in payments if name in ("All members", p["full_name"])
        ])


def show_reminders(member_id=None):
    """Show today's reminders. No member_id means everyone (admin)."""
    # Catches payments added after the scheduled run; no duplicates
    generate_reminders()
    reminders = get_todays_reminders(member_id)
    boxes = {"Upcoming": st.info, "Due today": st.warning,
             "Overdue": st.error}
    for r in reminders:
        name = f"{r['full_name']}: " if member_id is None else ""
        boxes[r["kind"]](
            f"{name}{r['message']} ({CURRENCY} {r['amount']:,.0f}, "
            f"due {r['due_date']})"
        )
    return len(reminders)


def show_payment_overview():
    """Admin dashboard: totals and today's reminders."""
    show_totals(get_payments())
    st.subheader("Today's fee reminders")
    if show_reminders() == 0:
        st.info("No fee reminders today.")


def show_member_reminders(member_id):
    show_reminders(member_id)
def show_member_payments(member_id):
    st.subheader("My payments")
    show_table(get_payments(member_id))