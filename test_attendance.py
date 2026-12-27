import tempfile
from pathlib import Path

import database
from attendance import (check_in, check_out, count_today, get_attendance,
                        get_open_visits)

with tempfile.TemporaryDirectory() as folder:
    database.DB_PATH = Path(folder) / "test.db"
    database.init_database()

    # Four test members with the same name
    connection = database.get_connection()
    with connection:
        for number in range(1, 5):
            connection.execute(
                "INSERT INTO members "
                "(username, password_hash, full_name, phone) "
                "VALUES (?, 'test', 'Test Member', ?)",
                (f"test{number}", f"000000{number}"),
            )
    connection.close()

    for member_id in range(1, 5):
        assert check_in(member_id)[0]
    assert len(get_open_visits()) == 4
    assert not check_in(1)[0]  # duplicate is rejected

    assert check_out(2)[0]
    assert {v["member_id"] for v in get_open_visits()} == {1, 3, 4}
    assert not check_out(2)[0]  # already checked out

    assert check_in(2)[0]  # a new visit later
    assert len(get_attendance(2)) == 2  # history is kept
    assert count_today() == 4

print("All attendance tests passed")