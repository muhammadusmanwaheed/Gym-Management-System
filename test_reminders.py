import tempfile
from datetime import date
from pathlib import Path

import database
from reminders import generate_reminders, get_todays_reminders

# Day of January 2027 -> expected reminder for a fee due on the 15th
CASES = {
    11: None, 12: "Upcoming", 13: "Upcoming", 14: "Upcoming",
    15: "Due today", 16: "Overdue", 17: "Overdue", 18: "Overdue", 19: None,
}


def run(command):
    connection = database.get_connection()
    with connection:
        connection.execute(command)
    connection.close()


# A temporary database keeps real records safe
with tempfile.TemporaryDirectory() as folder:
    database.DB_PATH = Path(folder) / "test.db"
    database.init_database()
    run("INSERT INTO members (id, username, password_hash, full_name, phone) "
        "VALUES (1, 'test1', 'x', 'Test Member', '0000001')")
    run("INSERT INTO packages (id, name, duration_days, price) "
        "VALUES (1, 'Test', 30, 1000)")
    run("INSERT INTO memberships "
        "(id, member_id, package_id, start_date, expiry_date) "
        "VALUES (1, 1, 1, '2027-01-01', '2027-01-31')")
    run("INSERT INTO payments (id, membership_id, amount, due_date, status) "
        "VALUES (1, 1, 1000, '2027-01-15', 'Unpaid')")

    for day, expected in CASES.items():
        today = date(2027, 1, day)
        assert generate_reminders(today) == (1 if expected else 0), day
        assert generate_reminders(today) == 0, day  # no duplicates
        kinds = [r["kind"] for r in get_todays_reminders(1, today)]
        assert kinds == ([expected] if expected else []), day
        assert get_todays_reminders(2, today) == []  # privacy

    run("UPDATE payments SET status = 'Paid', paid_date = '2027-01-18' "
        "WHERE id = 1")
    assert get_todays_reminders(1, date(2027, 1, 18)) == []
    assert generate_reminders(date(2027, 1, 16)) == 0

print("All reminder tests passed")