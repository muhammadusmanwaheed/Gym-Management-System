import hashlib
import hmac
import os

from database import get_connection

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


def check_username(username):
    """Return an error message, or None if the username is valid."""
    if not 3 <= len(username) <= 30 or not username.replace("_", "").isalnum():
        return "Username needs 3-30 letters, numbers or underscores."
    return None


def check_password(password):
    """Return an error message, or None if the password is long enough."""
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
        error = check_username(username) or check_password(password)
        if error:
            return error
        if password == "CHANGE_THIS_PASSWORD":
            return "Choose your own admin password in secrets.toml."
        with connection:
            connection.execute(
                "INSERT INTO admins (username, password_hash) VALUES (?, ?)",
                (username, hash_password(password)),
            )
        return None
    finally:
        connection.close()