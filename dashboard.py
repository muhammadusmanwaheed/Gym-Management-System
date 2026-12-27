from datetime import timedelta

import streamlit as st

from attendance import count_today, get_attendance, now
from member_management import get_members
from memberships import CURRENCY, get_memberships, get_summary
from payments import get_payments, show_reminders, total_amount
from style import stat_cards


def show_attendance_chart():
    st.subheader("Attendance overview")
    days = st.radio("Days", [7, 30, 90], horizontal=True)
    records = get_attendance()
    today = now().date()

    rows = []
    for back in range(days - 1, -1, -1):
        day = (today - timedelta(days=back)).isoformat()
        visits = len([r for r in records if r["Date"] == day])
        rows.append({"Date": day, "Visits": visits})
    st.area_chart(rows, x="Date", y="Visits")


def show_package_chart():
    st.subheader("Active memberships by package")
    counts = {}
    for item in get_memberships():
        if item["status"] == "Active":
            counts[item["package"]] = counts.get(item["package"], 0) + 1

    if not counts:
        st.info("No active memberships yet.")
        return
    st.vega_lite_chart({
        "data": {"values": [
            {"Package": name, "Members": total}
            for name, total in counts.items()
        ]},
        "mark": {"type": "arc", "innerRadius": 60},
        "encoding": {
            "theta": {"field": "Members", "type": "quantitative"},
            "color": {"field": "Package", "type": "nominal"},
        },
    })


def show_dashboard():
    st.title("Welcome back, Admin!")
    st.caption(now().strftime("%A, %d %B %Y"))
    summary = get_summary()
    payments = get_payments()

    stat_cards([
        ("👥 Total members", len(get_members())),
        ("✅ Active members", summary["active"]),
        ("⌛ Expired memberships", summary["expired"]),
        ("📅 Today's attendance", count_today()),
        ("💰 Collected", f"{CURRENCY} {total_amount(payments, 'Paid'):,.0f}"),
        ("💳 Pending", f"{CURRENCY} {total_amount(payments, 'Unpaid'):,.0f}"),
        ("🔁 Renewals in 7 days", len(summary["renewals"])),
    ])

    left, right = st.columns([3, 2])  # these stack on a phone
    with left:
        show_attendance_chart()
    with right:
        show_package_chart()

    st.subheader("Upcoming renewals")
    if summary["renewals"]:
        st.dataframe(
            [{"Member": r["full_name"], "Expiry": r["expiry_date"]}
             for r in summary["renewals"]],
            hide_index=True,
        )
    else:
        st.info("No renewals due soon.")

    st.subheader("Fee reminders")
    if show_reminders() == 0:
        st.info("No fee reminders today.")