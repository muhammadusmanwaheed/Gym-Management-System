import hashlib
import hmac
import os
import sqlite3
from getpass import getpass

from database import get_connection, init_database

ITERATIONS = 600_000  # repeating the hash makes guessing slower

# A dictionary of fixed queries, one for each role
LOGIN_QUERIES = {
    "admin": "SELECT id, password_hash FROM admins WHERE username = ?",
    "member": "SELECT id, password_hash FROM members WHERE username = ?",
}


def hash_password(password, salt=None):
    """Return 'salt$hash'. A random salt is made for new passwords."""
    if salt is None:
        salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    return salt.hex() + "$" + digest.hex()


def verify_password(password, stored_hash):
    """Hash the typed password with the same salt and compare."""
    salt_hex = stored_hash.split("$")[0]
    new_hash = hash_password(password, bytes.fromhex(salt_hex))
    return hmac.compare_digest(new_hash, stored_hash)


def check_new_account(username, password):
    """Return an error message, or None if the input is valid."""
    if not 3 <= len(username) <= 30 or not username.replace("_", "").isalnum():
        return "Username needs 3-30 letters, numbers or underscores."
    if len(password) < 8:
        return "Password needs at least 8 characters."
    return None


def login(role, username, password):
    """Return the user's id if the login is correct, otherwise None."""
    connection = get_connection()
    try:
        user = connection.execute(
            LOGIN_QUERIES[role], (username.strip(),)
        ).fetchone()
    finally:
        connection.close()

    if user and verify_password(password, user["password_hash"]):
        return user["id"]
    return None


def setup_first_admin(username, password):
    """Create the admin only if there is none. Return any error message."""
    connection = get_connection()
    try:
        if connection.execute("SELECT id FROM admins").fetchone():
            return None
        error = check_new_account(username, password)
        if error:
            return error
        if password == "CHANGE_THIS_PASSWORD":
            return "Choose your own admin password in secrets.toml."
        with connection:  # saves automatically if there is no error
            connection.execute(
                "INSERT INTO admins (username, password_hash) VALUES (?, ?)",
                (username, hash_password(password)),
            )
        return None
    finally:
        connection.close()


def create_member(username, password, full_name, phone):
    """Add a member account. Return a message describing the result."""
    error = check_new_account(username, password)
    if error:
        return error
    if not full_name or not phone:
        return "Name and phone are required."

    connection = get_connection()
    try:
        with connection:
            connection.execute(
                "INSERT INTO members (username, password_hash, full_name, phone) "
                "VALUES (?, ?, ?, ?)",
                (username, hash_password(password), full_name, phone),
            )
        return "Member created."
    except sqlite3.IntegrityError:
        return "That username or phone number is already used."
    finally:
        connection.close()


# Temporary helper to make a test member: python auth.py
if __name__ == "__main__":
    init_database()
    print("Create a DEMO member for testing")
    print(create_member(
        input("Username: ").strip(),
        getpass("Password (hidden while typing): "),
        input("Full name: ").strip(),
        input("Phone: ").strip(),
    ))