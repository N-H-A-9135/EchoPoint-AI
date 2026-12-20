"""Local user accounts for the EchoPoint AI desktop app (SQLite).

Passwords are stored as salted PBKDF2 hashes. At sign-up the user receives a
one-time recovery code that is needed to reset the password.
"""

from contextlib import contextmanager
import hashlib
import hmac
import os
from pathlib import Path
import re
import secrets
import sqlite3
from typing import NamedTuple

ROUNDS = 600_000
ACCOUNT_EMAIL = re.compile(r"[^\s@]+@[^\s@]+\.[^\s@]+")
DEFAULT_DB = Path(__file__).resolve().parent.parent / ".local" / "accounts.sqlite3"


class Identity(NamedTuple):
    email: str
    name: str
    version: int


@contextmanager
def database():
    path = Path(os.environ.get("ECHOPOINT_AUTH_DB", DEFAULT_DB))
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    try:
        with connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS accounts (
                    email TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    salt BLOB NOT NULL,
                    password_hash BLOB NOT NULL,
                    recovery_hash BLOB NOT NULL,
                    version INTEGER NOT NULL DEFAULT 1
                )
            """)
            yield connection
    finally:
        connection.close()


def password_digest(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ROUNDS)


def new_recovery_code():
    code = secrets.token_urlsafe(32)
    return code, hashlib.sha256(code.encode("ascii")).digest()


def validate_email(email):
    email = email.strip().casefold()
    if len(email) > 254 or not ACCOUNT_EMAIL.fullmatch(email):
        raise ValueError("Enter a valid email address.")
    return email


def validate_password(password, confirmation):
    if not 15 <= len(password) <= 128:
        raise ValueError("Use a password with 15 to 128 characters.")
    if password != confirmation:
        raise ValueError("The passwords must match.")


def create_account(name, email, password, confirmation):
    name = name.strip()
    if not 1 <= len(name) <= 80:
        raise ValueError("Enter a name of up to 80 characters.")
    email = validate_email(email)
    validate_password(password, confirmation)
    salt = secrets.token_bytes(16)
    code, recovery_hash = new_recovery_code()
    with database() as connection:
        result = connection.execute(
            """INSERT INTO accounts (email, name, salt, password_hash, recovery_hash)
               VALUES (?, ?, ?, ?, ?) ON CONFLICT(email) DO NOTHING""",
            (email, name, salt, password_digest(password, salt), recovery_hash),
        )
        if result.rowcount != 1:
            raise ValueError("An account already uses this email. Log in or reset its password.")
    return code


def sign_in(email, password):
    if not password or len(password) > 128:
        return None
    with database() as connection:
        row = connection.execute(
            "SELECT email, name, version, salt, password_hash FROM accounts WHERE email = ?",
            (email.strip().casefold(),),
        ).fetchone()
    # compare against a dummy hash when the email is unknown, so both cases take the same time
    salt, expected = row[3:] if row else (bytes(16), bytes(32))
    match = hmac.compare_digest(password_digest(password, salt), expected)
    return Identity(*row[:3]) if row and match else None


def session_is_current(identity):
    with database() as connection:
        return connection.execute(
            "SELECT 1 FROM accounts WHERE email = ? AND version = ?",
            (identity.email, identity.version),
        ).fetchone() is not None


def reset_password(email, recovery_code, password, confirmation):
    email = validate_email(email)
    validate_password(password, confirmation)
    code = recovery_code.strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{43}", code):
        raise ValueError("The email and recovery code did not match.")
    provided_hash = hashlib.sha256(code.encode("ascii")).digest()
    replacement, recovery_hash = new_recovery_code()
    salt = secrets.token_bytes(16)
    with database() as connection:
        # the code can be used only once; the version change ends older sessions
        result = connection.execute(
            """UPDATE accounts SET salt = ?, password_hash = ?, recovery_hash = ?, version = version + 1
               WHERE email = ? AND recovery_hash = ?""",
            (salt, password_digest(password, salt), recovery_hash, email, provided_hash),
        )
        if result.rowcount != 1:
            raise ValueError("The email and recovery code did not match.")
    return replacement
