from datetime import timedelta

from attendance import now
from auth import hash_password
from database import get_connection


def load_demo_data(password):
    """Add clearly labelled sample records, only if there are no members."""
    connection = get_connection()
    try:
        if connection.execute("SELECT 1 FROM members").fetchone():
            return
        hashes = [hash_password(password) for _ in range(3)]
        today = now().date()

        def day(offset):
            return (today + timedelta(days=offset)).isoformat()

        def add(query, values):
            return connection.execute(query, values).lastrowid

        with connection:  # all the sample data is saved, or none of it
            connection.execute("BEGIN IMMEDIATE")  # one loader at a time
            if connection.execute("SELECT 1 FROM members").fetchone():
                return
            package = add(
                "INSERT INTO packages (name, duration_days, price) "
                "VALUES (?, ?, ?)", ("Demo Monthly", 30, 3000))

            # (expiry offset, payment due offset, paid date)
            plans = ((20, 2, None), (5, 0, None), (-3, -10, day(-10)))
            for number, (expiry, due, paid) in enumerate(plans, start=1):
                member = add(
                    "INSERT INTO members "
                    "(username, password_hash, full_name, phone) "
                    "VALUES (?, ?, ?, ?)",
                    (f"demo{number}", hashes[number - 1],
                     f"Demo Member {number}", f"000000000{number}"))
                membership = add(
                    "INSERT INTO memberships "
                    "(member_id, package_id, start_date, expiry_date) "
                    "VALUES (?, ?, ?, ?)",
                    (member, package, day(-25), day(expiry)))
                add("INSERT INTO payments "
                    "(membership_id, amount, due_date, paid_date, status) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (membership, 3000, day(due), paid,
                     "Paid" if paid else "Unpaid"))
                for back in range(1, 7, number):
                    add("INSERT INTO attendance "
                        "(member_id, check_in, check_out) VALUES (?, ?, ?)",
                        (member, f"{day(-back)} 17:00:00",
                         f"{day(-back)} 18:30:00"))

            trainer = add(
                "INSERT INTO trainers (full_name, specialization, phone) "
                "VALUES (?, ?, ?)",
                ("Demo Trainer", "General Fitness", "0000000009"))
            add("INSERT INTO trainer_bookings "
                "(member_id, trainer_id, session_time) VALUES (1, ?, ?)",
                (trainer, f"{day(2)} 17:00:00"))
            add("INSERT INTO attendance (member_id, check_in) VALUES (1, ?)",
                (now().isoformat(sep=" ", timespec="seconds"),))
    finally:
        connection.close()