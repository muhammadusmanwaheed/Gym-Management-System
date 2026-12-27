import streamlit as st

from attendance import filter_records, get_attendance, now, total_hours
from member_management import get_members
from memberships import CURRENCY, get_memberships
from payments import get_payments
from style import stat_cards


def choose_period(key):
    """Return 'YYYY-MM-DD' for a day or 'YYYY-MM' for a month."""
    period = st.radio(
        "Period", ["Daily", "Monthly"], horizontal=True, key=f"{key}_period"
    )
    chosen = st.date_input(
        "Date (any day of the month for monthly)", now().date(),
        format="DD/MM/YYYY", key=f"{key}_date",
    )
    if period == "Daily":
        return chosen.isoformat()
    return chosen.strftime("%Y-%m")


def show_attendance_report():
    period = choose_period("attendance_report")
    records = filter_records(get_attendance(), period)
    stat_cards([
        ("Visits", len(records)),
        ("Completed hours", total_hours(records)),
    ])
    if not records:
        st.info("No visits in this period.")
        return

    counts = {}
    for record in records:
        counts[record["Date"]] = counts.get(record["Date"], 0) + 1
    st.bar_chart(
        [{"Date": day, "Visits": counts[day]} for day in sorted(counts)],
        x="Date", y="Visits",
    )
    st.dataframe(records, hide_index=True)


def show_payment_report():
    period = choose_period("payment_report")
    payments = get_payments()

    # Money received is counted on the date it was paid
    paid = [p for p in payments
            if p["paid_date"] and p["paid_date"].startswith(period)]
    # Unpaid fees are listed by their due date
    unpaid = [p for p in payments
              if p["status"] == "Unpaid" and p["due_date"].startswith(period)]

    stat_cards([
        ("Payments received", len(paid)),
        ("Amount collected",
         f"{CURRENCY} {sum(p['amount'] for p in paid):,.0f}"),
        ("Unpaid, due in period",
         f"{CURRENCY} {sum(p['amount'] for p in unpaid):,.0f}"),
    ])

    totals = {}
    for p in paid:
        totals[p["paid_date"]] = totals.get(p["paid_date"], 0) + p["amount"]
    if totals:
        st.bar_chart(
            [{"Date": day, "Amount": totals[day]} for day in sorted(totals)],
            x="Date", y="Amount",
        )

    if paid or unpaid:
        st.dataframe(
            [{"Member": p["full_name"], "Amount": p["amount"],
              "Due": p["due_date"], "Paid": p["paid_date"],
              "Status": p["status"]} for p in paid + unpaid],
            hide_index=True,
        )
    else:
        st.info("No payment activity in this period.")


def show_membership_report():
    """One row per member, using their most relevant membership."""
    memberships = get_memberships()
    rows = []
    for member in get_members():
        own = [m for m in memberships if m["member_id"] == member["id"]]
        current = None
        # Active comes first, then Upcoming, then the latest Expired one
        for status in ("Active", "Upcoming", "Expired"):
            matches = [m for m in own if m["status"] == status]
            if matches:
                current = matches[-1]
                break
        rows.append({
            "Member": member["full_name"],
            "Package": current["package"] if current else "-",
            "Expiry": current["expiry_date"] if current else "-",
            "Status": current["status"] if current else "No membership",
        })

    if not rows:
        st.info("No members yet.")
        return

    counts = {}
    for row in rows:
        counts[row["Status"]] = counts.get(row["Status"], 0) + 1
    stat_cards(list(counts.items()))
    st.bar_chart(
        [{"Status": name, "Members": total} for name, total in counts.items()],
        x="Status", y="Members",
    )
    st.dataframe(rows, hide_index=True)


def show_reports_page():
    st.title("Reports")
    attendance_tab, payment_tab, membership_tab = st.tabs(
        ["Attendance", "Payments", "Membership status"]
    )
    with attendance_tab:
        show_attendance_report()
    with payment_tab:
        show_payment_report()
    with membership_tab:
        show_membership_report()