
import sqlite3

from pathlib import Path
from contextlib import contextmanager
from datetime import datetime, timezone


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "sentinelrag.db"


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def get_connection():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(
        str(DB_PATH),
        timeout=30
    )

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 30000")

    return connection


@contextmanager
def get_db():
    connection = get_connection()

    try:
        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def _get_table_columns(connection, table_name):
    allowed_tables = {
        "users",
        "sessions",
        "chat_messages",
        "audit_logs",
        "documents"
    }

    if table_name not in allowed_tables:
        raise ValueError("Invalid table name.")

    rows = connection.execute(
        f"PRAGMA table_info({table_name})"
    ).fetchall()

    return {
        row["name"]
        for row in rows
    }


def _run_safe_migrations(connection):
    document_columns = _get_table_columns(
        connection,
        "documents"
    )

    if "is_active" not in document_columns:
        connection.execute(
            """
            ALTER TABLE documents
            ADD COLUMN is_active INTEGER NOT NULL DEFAULT 1
            """
        )

    session_columns = _get_table_columns(
        connection,
        "sessions"
    )

    if "revoked_at" not in session_columns:
        connection.execute(
            """
            ALTER TABLE sessions
            ADD COLUMN revoked_at TEXT
            """
        )


def _create_tables(connection):
    statements = [
        """
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            username TEXT NOT NULL UNIQUE,
            email TEXT UNIQUE,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL
                CHECK(role IN ('Employee', 'HR', 'Admin')),
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """,

        """
        CREATE TABLE IF NOT EXISTS sessions (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            token_hash TEXT NOT NULL UNIQUE,
            created_at TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            revoked_at TEXT,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
        """,

        """
        CREATE TABLE IF NOT EXISTS chat_messages (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            conversation_id TEXT NOT NULL,
            message_role TEXT NOT NULL
                CHECK(message_role IN ('user', 'assistant')),
            content TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
        """,

        """
        CREATE TABLE IF NOT EXISTS audit_logs (
            id TEXT PRIMARY KEY,
            actor_user_id TEXT,
            action TEXT NOT NULL,
            target_type TEXT,
            target_id TEXT,
            details TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY(actor_user_id) REFERENCES users(id)
        )
        """,

        """
        CREATE TABLE IF NOT EXISTS documents (
            id TEXT PRIMARY KEY,
            filename TEXT NOT NULL UNIQUE,
            title TEXT NOT NULL,
            access_level TEXT NOT NULL
                CHECK(access_level IN ('Employee', 'HR')),
            tenant_id TEXT NOT NULL DEFAULT 'northwind',
            trust_level TEXT NOT NULL DEFAULT 'trusted',
            storage_path TEXT NOT NULL,
            uploaded_by TEXT,
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY(uploaded_by) REFERENCES users(id)
        )
        """
    ]

    for statement in statements:
        connection.execute(statement)


def _create_indexes(connection):
    statements = [
        """
        CREATE INDEX IF NOT EXISTS idx_sessions_user
        ON sessions(user_id)
        """,

        """
        CREATE INDEX IF NOT EXISTS idx_sessions_expiry
        ON sessions(expires_at)
        """,

        """
        CREATE INDEX IF NOT EXISTS idx_chat_user
        ON chat_messages(user_id, created_at)
        """,

        """
        CREATE INDEX IF NOT EXISTS idx_chat_conversation
        ON chat_messages(conversation_id)
        """,

        """
        CREATE INDEX IF NOT EXISTS idx_chat_user_conversation
        ON chat_messages(user_id, conversation_id, created_at)
        """,

        """
        CREATE INDEX IF NOT EXISTS idx_audit_actor
        ON audit_logs(actor_user_id, created_at)
        """,

        """
        CREATE INDEX IF NOT EXISTS idx_audit_created
        ON audit_logs(created_at)
        """,

        """
        CREATE INDEX IF NOT EXISTS idx_documents_active
        ON documents(is_active)
        """,

        """
        CREATE INDEX IF NOT EXISTS idx_documents_tenant
        ON documents(tenant_id)
        """
    ]

    for statement in statements:
        connection.execute(statement)


def initialize_database():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    with get_db() as connection:
        _create_tables(connection)

        _run_safe_migrations(connection)

        _create_indexes(connection)


if __name__ == "__main__":
    initialize_database()

    print("SentinelRAG database initialized.")
    print("Database location:", DB_PATH)
