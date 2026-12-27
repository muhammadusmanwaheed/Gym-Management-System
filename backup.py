import sqlite3
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from database import DB_PATH

BACKUP_DIR = Path(__file__).parent / "backups"


def copy_database(source, target):
    """Copy one SQLite database into another safely."""
    source_db = sqlite3.connect(source)
    target_db = sqlite3.connect(target)
    try:
        source_db.backup(target_db)
    finally:
        source_db.close()
        target_db.close()


def create_backup():
    if not DB_PATH.exists():
        raise SystemExit("There is no database to back up.")
    BACKUP_DIR.mkdir(exist_ok=True)
    target = BACKUP_DIR / f"gym-{datetime.now():%Y%m%d-%H%M%S-%f}.db"
    copy_database(DB_PATH, target)
    return target


def restore_backup(file):
    if not Path(file).is_file():
        raise SystemExit("Backup file not found.")
    check = sqlite3.connect(file)
    try:
        result = check.execute("PRAGMA integrity_check").fetchone()[0]
        check.execute("SELECT id FROM members LIMIT 1")
    finally:
        check.close()
    if result != "ok":
        raise SystemExit("This backup is damaged.")
    if DB_PATH.exists():
        print("Current data saved first:", create_backup())
    copy_database(file, DB_PATH)
    print("Database restored.")


def backup_bytes():
    """A copy of the database for the download button."""
    with tempfile.TemporaryDirectory() as folder:
        target = Path(folder) / "copy.db"
        copy_database(DB_PATH, target)
        return target.read_bytes()


if __name__ == "__main__":
    if sys.argv[1:] == ["backup"]:
        print("Backup created:", create_backup())
    elif len(sys.argv) == 3 and sys.argv[1] == "restore":
        restore_backup(sys.argv[2])
    else:
        print("Use: python backup.py backup")
        print("  or: python backup.py restore backups\\FILE.db")