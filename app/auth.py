
import hashlib
import secrets
import uuid

from datetime import datetime, timedelta, timezone

from argon2 import PasswordHasher
from argon2.exceptions import (
    VerifyMismatchError,
    VerificationError,
    InvalidHashError
)

from database import get_db, utc_now


password_hasher = PasswordHasher()

SESSION_HOURS = 8
VALID_ROLES = ("Employee", "HR", "Admin")
MAX_USERNAME_LENGTH = 64
MAX_FULL_NAME_LENGTH = 120
MAX_EMAIL_LENGTH = 254
MAX_PASSWORD_LENGTH = 256


def hash_password(password):
    if not isinstance(password, str):
        raise ValueError("Password must be text.")

    if len(password) < 12:
        raise ValueError(
            "Password must contain at least 12 characters."
        )

    if len(password) > MAX_PASSWORD_LENGTH:
        raise ValueError("Password is too long.")

    return password_hasher.hash(password)


def verify_password(password_hash, password):
    if not isinstance(password_hash, str):
        return False

    if not isinstance(password, str):
        return False

    try:
        return password_hasher.verify(
            password_hash,
            password
        )

    except (
        VerifyMismatchError,
        VerificationError,
        InvalidHashError,
        TypeError,
        ValueError
    ):
        return False


def create_user(
    username,
    password,
    full_name,
    role,
    email=None
):
    if not isinstance(username, str):
        raise ValueError("Invalid username.")

    if not isinstance(full_name, str):
        raise ValueError("Invalid full name.")

    username = username.strip().lower()
    full_name = full_name.strip()

    if not username or not full_name:
        raise ValueError(
            "Username and full name are required."
        )

    if len(username) > MAX_USERNAME_LENGTH:
        raise ValueError("Username is too long.")

    if len(full_name) > MAX_FULL_NAME_LENGTH:
        raise ValueError("Full name is too long.")

    if role not in VALID_ROLES:
        raise ValueError("Invalid role.")

    if email is not None:
        if not isinstance(email, str):
            raise ValueError("Invalid email address.")

        email = email.strip().lower() or None

        if email and len(email) > MAX_EMAIL_LENGTH:
            raise ValueError("Email address is too long.")

    user_id = str(uuid.uuid4())
    now = utc_now()
    password_hash = hash_password(password)

    with get_db() as connection:
        connection.execute(
            """
            INSERT INTO users (
                id,
                username,
                email,
                password_hash,
                full_name,
                role,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                username,
                email,
                password_hash,
                full_name,
                role,
                now,
                now
            )
        )

    return user_id


def authenticate_user(username, password):
    if not isinstance(username, str):
        return None

    if not isinstance(password, str):
        return None

    username = username.strip().lower()

    if not username or len(username) > MAX_USERNAME_LENGTH:
        return None

    if len(password) > MAX_PASSWORD_LENGTH:
        return None

    with get_db() as connection:
        user = connection.execute(
            """
            SELECT
                id,
                username,
                full_name,
                role,
                password_hash,
                is_active
            FROM users
            WHERE username = ?
            """,
            (username,)
        ).fetchone()

    if user is None or not user["is_active"]:
        return None

    if not verify_password(
        user["password_hash"],
        password
    ):
        return None

    try:
        needs_rehash = password_hasher.check_needs_rehash(
            user["password_hash"]
        )
    except (InvalidHashError, TypeError, ValueError):
        return None

    if needs_rehash:
        new_hash = hash_password(password)

        with get_db() as connection:
            connection.execute(
                """
                UPDATE users
                SET password_hash = ?,
                    updated_at = ?
                WHERE id = ?
                  AND is_active = 1
                """,
                (
                    new_hash,
                    utc_now(),
                    user["id"]
                )
            )

    return {
        "id": user["id"],
        "username": user["username"],
        "full_name": user["full_name"],
        "role": user["role"]
    }


def create_session(user_id):
    if not isinstance(user_id, str) or not user_id.strip():
        raise ValueError("Invalid user ID.")

    raw_token = secrets.token_urlsafe(32)

    token_hash = hashlib.sha256(
        raw_token.encode("utf-8")
    ).hexdigest()

    session_id = str(uuid.uuid4())

    created = datetime.now(timezone.utc)

    expires = created + timedelta(
        hours=SESSION_HOURS
    )

    with get_db() as connection:
        user = connection.execute(
            """
            SELECT id
            FROM users
            WHERE id = ?
              AND is_active = 1
            """,
            (user_id,)
        ).fetchone()

        if user is None:
            raise PermissionError(
                "Cannot create a session for an inactive or missing user."
            )

        connection.execute(
            """
            INSERT INTO sessions (
                id,
                user_id,
                token_hash,
                created_at,
                expires_at
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                session_id,
                user_id,
                token_hash,
                created.isoformat(),
                expires.isoformat()
            )
        )

    return raw_token


def get_session_user(raw_token):
    if not isinstance(raw_token, str) or not raw_token:
        return None

    if len(raw_token) > 512:
        return None

    token_hash = hashlib.sha256(
        raw_token.encode("utf-8")
    ).hexdigest()

    now = datetime.now(timezone.utc).isoformat()

    with get_db() as connection:
        user = connection.execute(
            """
            SELECT
                users.id,
                users.username,
                users.full_name,
                users.role,
                sessions.id AS session_id
            FROM sessions
            JOIN users
                ON users.id = sessions.user_id
            WHERE sessions.token_hash = ?
              AND sessions.revoked_at IS NULL
              AND sessions.expires_at > ?
              AND users.is_active = 1
            """,
            (
                token_hash,
                now
            )
        ).fetchone()

    if user is None:
        return None

    return {
        "id": user["id"],
        "username": user["username"],
        "full_name": user["full_name"],
        "role": user["role"],
        "session_id": user["session_id"]
    }


def revoke_session(raw_token):
    if not isinstance(raw_token, str) or not raw_token:
        return

    if len(raw_token) > 512:
        return

    token_hash = hashlib.sha256(
        raw_token.encode("utf-8")
    ).hexdigest()

    with get_db() as connection:
        connection.execute(
            """
            UPDATE sessions
            SET revoked_at = ?
            WHERE token_hash = ?
              AND revoked_at IS NULL
            """,
            (
                utc_now(),
                token_hash
            )
        )
