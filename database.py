import sqlite3
from pathlib import Path
import os

# The database file is kept in the same folder as this code
DB_PATH = Path(os.environ.get("GYM_DB_PATH",
                              Path(__file__).parent / "gym.db"))

# A tuple of SQL commands, one for each table or index
TABLES = (
    """CREATE TABLE IF NOT EXISTS admins (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE COLLATE NOCASE,
        password_hash TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
    )""",
    """CREATE TABLE IF NOT EXISTS members (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE COLLATE NOCASE,
        password_hash TEXT NOT NULL,
        full_name TEXT NOT NULL,
        phone TEXT NOT NULL UNIQUE,
        email TEXT UNIQUE COLLATE NOCASE,
        created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
    )""",
    """CREATE TABLE IF NOT EXISTS packages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE COLLATE NOCASE,
        duration_days INTEGER NOT NULL CHECK (duration_days > 0),
        price REAL NOT NULL CHECK (price >= 0)
    )""",
    # The admin types the expiry date; it is never calculated
    """CREATE TABLE IF NOT EXISTS memberships (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        member_id INTEGER NOT NULL REFERENCES members(id) ON DELETE CASCADE,
        package_id INTEGER NOT NULL REFERENCES packages(id),
        start_date TEXT NOT NULL CHECK (date(start_date) IS start_date),
        expiry_date TEXT NOT NULL CHECK (date(expiry_date) IS expiry_date),
        CHECK (expiry_date >= start_date),
        UNIQUE (member_id, start_date)
    )""",
    """CREATE TABLE IF NOT EXISTS attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        member_id INTEGER NOT NULL REFERENCES members(id) ON DELETE CASCADE,
        check_in TEXT NOT NULL CHECK (datetime(check_in) IS check_in),
        check_out TEXT CHECK (datetime(check_out) IS check_out),
        CHECK (check_out >= check_in)
    )""",
    # A member can have only one visit without a check-out
    """CREATE UNIQUE INDEX IF NOT EXISTS one_open_visit
        ON attendance (member_id) WHERE check_out IS NULL""",
    """CREATE TABLE IF NOT EXISTS trainers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        full_name TEXT NOT NULL,
        specialization TEXT NOT NULL,
        phone TEXT NOT NULL UNIQUE,
        is_available INTEGER NOT NULL DEFAULT 1 CHECK (is_available IN (0, 1))
    )""",
    """CREATE TABLE IF NOT EXISTS trainer_bookings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        member_id INTEGER NOT NULL REFERENCES members(id) ON DELETE CASCADE,
        trainer_id INTEGER NOT NULL REFERENCES trainers(id) ON DELETE CASCADE,
        session_time TEXT NOT NULL CHECK (datetime(session_time) IS session_time),
        status TEXT NOT NULL DEFAULT 'Pending'
            CHECK (status IN ('Pending', 'Approved', 'Rejected')),
        UNIQUE (member_id, trainer_id, session_time)
    )""",
    # The member is found through membership_id
    """CREATE TABLE IF NOT EXISTS payments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        membership_id INTEGER NOT NULL
            REFERENCES memberships(id) ON DELETE CASCADE,
        amount REAL NOT NULL CHECK (amount > 0),
        due_date TEXT NOT NULL CHECK (date(due_date) IS due_date),
        paid_date TEXT CHECK (date(paid_date) IS paid_date),
        status TEXT NOT NULL DEFAULT 'Unpaid'
            CHECK (status IN ('Paid', 'Unpaid')),
        CHECK ((status = 'Paid') = (paid_date IS NOT NULL)),
        UNIQUE (membership_id, due_date)
    )""",
        """CREATE TABLE IF NOT EXISTS reminder_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        payment_id INTEGER NOT NULL
            REFERENCES payments(id) ON DELETE CASCADE,
        reminder_date TEXT NOT NULL,
        kind TEXT NOT NULL,
        message TEXT NOT NULL,
        UNIQUE (payment_id, reminder_date)
    )""",
)


def get_connection():
    """Open a connection to the database."""
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row  # read columns by name
    connection.execute("PRAGMA foreign_keys = ON")  # enforce relationships
    return connection


def init_database():
    """Create any missing tables. Existing data is kept."""
    connection = get_connection()
    try:
        connection.execute("BEGIN")  # start a transaction
        for command in TABLES:
            connection.execute(command)
        connection.commit()
    except sqlite3.Error:
        connection.rollback()  # undo everything if one command fails
        raise
    finally:
        connection.close()


def get_table_names():
    """Return a list of the tables in the database."""
    connection = get_connection()
    try:
        rows = connection.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type = 'table' AND name NOT LIKE 'sqlite_%' "
            "ORDER BY name"
        ).fetchall()
        return [row["name"] for row in rows]
    finally:
        connection.close()


# Runs only with: python database.py
if __name__ == "__main__":
    init_database()
    for table_name in get_table_names():
        print(table_name)