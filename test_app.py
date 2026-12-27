from datetime import timedelta
from pathlib import Path
import tempfile

from streamlit.testing.v1 import AppTest

import database
from reminders import gym_today

ADMIN_PAGES = ["Dashboard", "Members", "Memberships", "Attendance",
               "Trainers", "Bookings", "Payments", "Reports", "Backup"]
MEMBER_PAGES = ["Dashboard", "Profile", "Attendance", "Payments", "Trainers"]


def add_test_records():
    today = gym_today()
    later = today + timedelta(days=5)
    connection = database.get_connection()
    with connection:
        for command, values in (
            ("INSERT INTO members (username, password_hash, full_name, phone) "
             "VALUES ('test1', 'x', 'Test Member', '0000001')", ()),
            ("INSERT INTO packages (name, duration_days, price) "
             "VALUES ('Test', 30, 1000)", ()),
            ("INSERT INTO memberships (member_id, package_id, start_date, "
             "expiry_date) VALUES (1, 1, ?, ?)", (str(today), str(later))),
            ("INSERT INTO payments (membership_id, amount, due_date) "
             "VALUES (1, 1000, ?)", (str(today),)),
            ("INSERT INTO attendance (member_id, check_in) VALUES (1, ?)",
             (f"{today} 00:00:00",)),
            ("INSERT INTO trainers (full_name, specialization, phone) "
             "VALUES ('Test Trainer', 'Fitness', '0000002')", ()),
            ("INSERT INTO trainer_bookings (member_id, trainer_id, "
             "session_time) VALUES (1, 1, ?)", (f"{later} 17:00:00",)),
        ):
            connection.execute(command, values)
    connection.close()


def check_pages(role, pages):
    app = AppTest.from_file("app.py", default_timeout=30)
    app.secrets["admin"] = {"username": "admin", "password": "test-only-123"}
    app.session_state["role"] = role
    app.session_state["user_id"] = 1
    app.run()
    for page in pages:
        app.sidebar.radio[0].set_value(page).run()
        assert not app.exception, f"{role} {page}: {app.exception}"
        print(f"OK: {role} {page}")


# A temporary database keeps your real records safe
with tempfile.TemporaryDirectory() as folder:
    database.DB_PATH = Path(folder) / "test.db"
    database.init_database()
    add_test_records()
    check_pages("admin", ADMIN_PAGES)
    check_pages("member", MEMBER_PAGES)

print("All pages opened without errors")