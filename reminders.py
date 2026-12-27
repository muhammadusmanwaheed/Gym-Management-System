from datetime import date, datetime, timedelta, timezone

from database import get_connection

# Pakistan time (UTC+5)
GYM_TIMEZONE = timezone(timedelta(hours=5))
UPCOMING_DAYS = 3  # days before the due date
OVERDUE_DAYS = 3   # days after the due date


def gym_today():
    return datetime.now(GYM_TIMEZONE).date()


def get_reminder(due_date, status, today):
    """Return (kind, message) for one payment, or None."""
    if status == "Paid":
        return None
    days_left = (date.fromisoformat(due_date) - today).days
    if 1 <= days_left <= UPCOMING_DAYS:
        unit = "day" if days_left == 1 else "days"
        return ("Upcoming",
                f"Your gym membership fee is due in {days_left} {unit}. "
                "Please make your payment on time.")
    if days_left == 0:
        return ("Due today",
                "Your gym membership fee is due today. "
                "Please submit your payment.")
    if -OVERDUE_DAYS <= days_left < 0:
        return ("Overdue",
                "Your gym fee payment date has passed. Please submit your "
                "outstanding fee as soon as possible.")
    return None


def generate_reminders(today=None):
    """Save today's reminders. Return how many new ones were created."""
    today = today or gym_today()
    created = 0
    connection = get_connection()
    try:
        with connection:
            payments = connection.execute(
                "SELECT id, due_date, status FROM payments "
                "WHERE status = 'Unpaid'"
            ).fetchall()
            for payment in payments:
                reminder = get_reminder(
                    payment["due_date"], payment["status"], today
                )
                if reminder:
                    # UNIQUE in the table blocks a second copy for the day
                    cursor = connection.execute(
                        "INSERT OR IGNORE INTO reminder_log "
                        "(payment_id, reminder_date, kind, message) "
                        "VALUES (?, ?, ?, ?)",
                        (payment["id"], today.isoformat(), *reminder),
                    )
                    created += cursor.rowcount
        return created
    finally:
        connection.close()


def get_todays_reminders(member_id=None, today=None):
    """Today's reminders for payments that are still unpaid."""
    today = today or gym_today()
    connection = get_connection()
    try:
        rows = connection.execute(
            "SELECT m.full_name, r.kind, r.message, p.amount, p.due_date "
            "FROM reminder_log r "
            "JOIN payments p ON p.id = r.payment_id "
            "JOIN memberships ms ON ms.id = p.membership_id "
            "JOIN members m ON m.id = ms.member_id "
            "WHERE r.reminder_date = ? AND p.status = 'Unpaid' "
            "AND (? IS NULL OR ms.member_id = ?) "
            "ORDER BY p.due_date",
            (today.isoformat(), member_id, member_id),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        connection.close()