
import json
import uuid
from pathlib import Path

from auth import hash_password, create_user
from database import get_db, utc_now


VALID_ROLES = ("Employee", "HR", "Admin")
VALID_ACCESS_LEVELS = ("Employee", "HR")
VALID_TRUST_LEVELS = ("trusted", "untrusted")

BASE_DIR = Path(__file__).resolve().parent.parent
MANAGED_DOCUMENTS_DIR = BASE_DIR / "documents" / "managed"

MAX_DOCUMENT_SIZE = 2 * 1024 * 1024
CHUNK_SIZE = 200
CURRENT_TENANT = "northwind"


# ==================================================
# ADMIN AUTHORIZATION
# ==================================================

def require_admin(actor_user_id):
    if not actor_user_id:
        raise PermissionError("Active admin account required.")

    with get_db() as connection:
        actor = connection.execute(
            """
            SELECT id, role, is_active
            FROM users
            WHERE id = ?
            """,
            (actor_user_id,)
        ).fetchone()

    if actor is None or not actor["is_active"]:
        raise PermissionError("Active user account required.")

    if actor["role"] != "Admin":
        raise PermissionError("Admin privileges required.")

    return True


# ==================================================
# AUDIT LOGGING
# ==================================================

def write_audit_log(
    connection,
    actor_user_id,
    action,
    target_type=None,
    target_id=None,
    details=None
):
    connection.execute(
        """
        INSERT INTO audit_logs (
            id,
            actor_user_id,
            action,
            target_type,
            target_id,
            details,
            created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            str(uuid.uuid4()),
            actor_user_id,
            action,
            target_type,
            target_id,
            json.dumps(details or {}),
            utc_now()
        )
    )


def _active_admin_count(connection):
    row = connection.execute(
        """
        SELECT COUNT(*) AS total
        FROM users
        WHERE role = 'Admin'
          AND is_active = 1
        """
    ).fetchone()

    return row["total"]


def _prevent_last_admin_removal(connection, target_user_id):
    target = connection.execute(
        """
        SELECT role, is_active
        FROM users
        WHERE id = ?
        """,
        (target_user_id,)
    ).fetchone()

    if target is None:
        raise ValueError("User not found.")

    if target["role"] == "Admin" and target["is_active"]:
        if _active_admin_count(connection) <= 1:
            raise ValueError(
                "The last active Admin cannot be removed or demoted."
            )


# ==================================================
# INPUT VALIDATION
# ==================================================

def _validate_text(value, field_name, max_length=200):
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be text.")

    value = value.strip()

    if not value:
        raise ValueError(f"{field_name} is required.")

    if len(value) > max_length:
        raise ValueError(f"{field_name} is too long.")

    return value


def _validate_email(email):
    if email is None:
        return None

    if not isinstance(email, str):
        raise ValueError("Invalid email address.")

    email = email.strip().lower()

    if not email:
        return None

    if len(email) > 254 or "@" not in email:
        raise ValueError("Invalid email address.")

    return email


def _validate_document_content(content):
    if not isinstance(content, str):
        raise ValueError("Document content must be text.")

    content = content.strip()

    if not content:
        raise ValueError("Document content cannot be empty.")

    if len(content.encode("utf-8")) > MAX_DOCUMENT_SIZE:
        raise ValueError("Document exceeds the 2 MB size limit.")

    return content


def _validate_access_level(access_level):
    if access_level not in VALID_ACCESS_LEVELS:
        raise ValueError("Invalid document access level.")


# ==================================================
# USER MANAGEMENT
# ==================================================

def admin_list_users(actor_user_id):
    require_admin(actor_user_id)

    with get_db() as connection:
        rows = connection.execute(
            """
            SELECT
                id,
                username,
                email,
                full_name,
                role,
                is_active,
                created_at,
                updated_at
            FROM users
            ORDER BY created_at DESC
            """
        ).fetchall()

    return [dict(row) for row in rows]


def admin_create_user(
    actor_user_id,
    username,
    password,
    full_name,
    role,
    email=None
):
    require_admin(actor_user_id)

    if role not in VALID_ROLES:
        raise ValueError("Invalid user role.")

    username = _validate_text(username, "Username", 100)
    full_name = _validate_text(full_name, "Full name", 200)
    email = _validate_email(email)

    user_id = create_user(
        username=username,
        password=password,
        full_name=full_name,
        role=role,
        email=email
    )

    with get_db() as connection:
        write_audit_log(
            connection,
            actor_user_id,
            "USER_CREATED",
            "user",
            user_id,
            {
                "username": username.lower(),
                "role": role
            }
        )

    return user_id


def admin_update_user(
    actor_user_id,
    target_user_id,
    full_name,
    email=None
):
    require_admin(actor_user_id)

    full_name = _validate_text(full_name, "Full name", 200)
    email = _validate_email(email)

    with get_db() as connection:
        target = connection.execute(
            "SELECT id FROM users WHERE id = ?",
            (target_user_id,)
        ).fetchone()

        if target is None:
            raise ValueError("User not found.")

        connection.execute(
            """
            UPDATE users
            SET full_name = ?,
                email = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                full_name,
                email,
                utc_now(),
                target_user_id
            )
        )

        write_audit_log(
            connection,
            actor_user_id,
            "USER_UPDATED",
            "user",
            target_user_id,
            {"full_name": full_name}
        )


def admin_change_role(
    actor_user_id,
    target_user_id,
    new_role
):
    require_admin(actor_user_id)

    if new_role not in VALID_ROLES:
        raise ValueError("Invalid role.")

    if actor_user_id == target_user_id:
        raise ValueError("You cannot change your own role.")

    with get_db() as connection:
        target = connection.execute(
            """
            SELECT id, role, is_active
            FROM users
            WHERE id = ?
            """,
            (target_user_id,)
        ).fetchone()

        if target is None:
            raise ValueError("User not found.")

        old_role = target["role"]

        if old_role == new_role:
            return

        if old_role == "Admin" and target["is_active"]:
            if new_role != "Admin":
                _prevent_last_admin_removal(
                    connection,
                    target_user_id
                )

        connection.execute(
            """
            UPDATE users
            SET role = ?, updated_at = ?
            WHERE id = ?
            """,
            (new_role, utc_now(), target_user_id)
        )

        connection.execute(
            """
            UPDATE sessions
            SET revoked_at = ?
            WHERE user_id = ?
              AND revoked_at IS NULL
            """,
            (utc_now(), target_user_id)
        )

        write_audit_log(
            connection,
            actor_user_id,
            "USER_ROLE_CHANGED",
            "user",
            target_user_id,
            {
                "old_role": old_role,
                "new_role": new_role,
                "sessions_revoked": True
            }
        )


def admin_set_user_active(
    actor_user_id,
    target_user_id,
    is_active
):
    require_admin(actor_user_id)

    if not isinstance(is_active, bool):
        raise ValueError("Invalid account status.")

    if actor_user_id == target_user_id and not is_active:
        raise ValueError("You cannot deactivate your own account.")

    with get_db() as connection:
        target = connection.execute(
            """
            SELECT id, role, is_active
            FROM users
            WHERE id = ?
            """,
            (target_user_id,)
        ).fetchone()

        if target is None:
            raise ValueError("User not found.")

        if bool(target["is_active"]) == is_active:
            return

        if target["role"] == "Admin" and target["is_active"]:
            if not is_active:
                _prevent_last_admin_removal(
                    connection,
                    target_user_id
                )

        connection.execute(
            """
            UPDATE users
            SET is_active = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                1 if is_active else 0,
                utc_now(),
                target_user_id
            )
        )

        if not is_active:
            connection.execute(
                """
                UPDATE sessions
                SET revoked_at = ?
                WHERE user_id = ?
                  AND revoked_at IS NULL
                """,
                (utc_now(), target_user_id)
            )

        write_audit_log(
            connection,
            actor_user_id,
            "USER_ACTIVATED" if is_active else "USER_DEACTIVATED",
            "user",
            target_user_id
        )


def admin_reset_password(
    actor_user_id,
    target_user_id,
    new_password
):
    require_admin(actor_user_id)

    if not isinstance(new_password, str):
        raise ValueError("Password must be text.")

    if len(new_password) < 12:
        raise ValueError(
            "Password must contain at least 12 characters."
        )

    if len(new_password) > 256:
        raise ValueError("Password is too long.")

    new_hash = hash_password(new_password)

    with get_db() as connection:
        target = connection.execute(
            "SELECT id FROM users WHERE id = ?",
            (target_user_id,)
        ).fetchone()

        if target is None:
            raise ValueError("User not found.")

        connection.execute(
            """
            UPDATE users
            SET password_hash = ?, updated_at = ?
            WHERE id = ?
            """,
            (new_hash, utc_now(), target_user_id)
        )

        connection.execute(
            """
            UPDATE sessions
            SET revoked_at = ?
            WHERE user_id = ?
              AND revoked_at IS NULL
            """,
            (utc_now(), target_user_id)
        )

        write_audit_log(
            connection,
            actor_user_id,
            "USER_PASSWORD_RESET",
            "user",
            target_user_id
        )


# ==================================================
# AUDIT LOG MANAGEMENT
# ==================================================

def admin_get_audit_logs(actor_user_id, limit=200):
    require_admin(actor_user_id)

    try:
        limit = int(limit)
    except (TypeError, ValueError):
        raise ValueError("Invalid audit log limit.")

    limit = max(1, min(limit, 1000))

    with get_db() as connection:
        rows = connection.execute(
            """
            SELECT
                audit_logs.id,
                audit_logs.action,
                audit_logs.target_type,
                audit_logs.target_id,
                audit_logs.details,
                audit_logs.created_at,
                users.username AS actor_username
            FROM audit_logs
            LEFT JOIN users
                ON users.id = audit_logs.actor_user_id
            ORDER BY audit_logs.created_at DESC
            LIMIT ?
            """,
            (limit,)
        ).fetchall()

    return [dict(row) for row in rows]


# ==================================================
# DOCUMENT HELPERS
# ==================================================

def split_document_into_chunks(content):
    content = _validate_document_content(content)

    return [
        content[index:index + CHUNK_SIZE]
        for index in range(0, len(content), CHUNK_SIZE)
    ]


def _get_document(actor_user_id, document_id):
    require_admin(actor_user_id)

    with get_db() as connection:
        row = connection.execute(
            """
            SELECT *
            FROM documents
            WHERE id = ?
            """,
            (document_id,)
        ).fetchone()

    if row is None:
        raise ValueError("Document not found.")

    return dict(row)


def _safe_document_path(storage_path):
    if not storage_path:
        raise ValueError("Document storage path is missing.")

    path = Path(storage_path).resolve()
    managed_root = MANAGED_DOCUMENTS_DIR.resolve()

    try:
        path.relative_to(managed_root)
    except ValueError:
        raise ValueError(
            "Document storage path is outside the managed folder."
        )

    return path


def _remove_document_chunks(collection, filename):
    result = collection.get(
        where={"filename": filename},
        include=["documents", "metadatas"]
    )

    ids = result.get("ids", [])

    if ids:
        collection.delete(ids=ids)

    return result


def _restore_document_chunks(collection, old_data):
    ids = old_data.get("ids", [])
    documents = old_data.get("documents") or []
    metadatas = old_data.get("metadatas") or []

    if ids:
        collection.upsert(
            ids=ids,
            documents=documents,
            metadatas=metadatas
        )


def _build_chunk_metadata_list(
    filename,
    title,
    access_level,
    tenant_id,
    trust_level,
    count
):
    return [
        {
            "filename": filename,
            "title": title,
            "access_level": access_level,
            "tenant_id": tenant_id,
            "trust_level": trust_level
        }
        for _ in range(count)
    ]


# ==================================================
# LIST DOCUMENTS
# ==================================================

def admin_list_documents(actor_user_id):
    require_admin(actor_user_id)

    with get_db() as connection:
        rows = connection.execute(
            """
            SELECT
                documents.id,
                documents.filename,
                documents.title,
                documents.access_level,
                documents.tenant_id,
                documents.trust_level,
                documents.is_active,
                documents.created_at,
                documents.updated_at,
                users.username AS uploaded_by_username
            FROM documents
            LEFT JOIN users
                ON users.id = documents.uploaded_by
            ORDER BY documents.created_at DESC
            """
        ).fetchall()

    return [dict(row) for row in rows]


# ==================================================
# GET DOCUMENT CONTENT
# ==================================================

def admin_get_document(actor_user_id, document_id):
    document = _get_document(actor_user_id, document_id)

    path = _safe_document_path(document["storage_path"])

    if not path.is_file():
        raise FileNotFoundError(
            "Document file is missing from storage."
        )

    content = path.read_text(encoding="utf-8")

    return {
        "id": document["id"],
        "filename": document["filename"],
        "title": document["title"],
        "access_level": document["access_level"],
        "trust_level": document["trust_level"],
        "is_active": bool(document["is_active"]),
        "content": content
    }


# ==================================================
# UPLOAD DOCUMENT
# ==================================================

def admin_upload_document(
    actor_user_id,
    original_filename,
    file_bytes,
    title,
    access_level,
    collection
):
    require_admin(actor_user_id)

    if collection is None:
        raise ValueError("Knowledge database is unavailable.")

    if not isinstance(original_filename, str):
        raise ValueError("Invalid filename.")

    if Path(original_filename).name != original_filename:
        raise ValueError("Invalid filename.")

    if not original_filename.lower().endswith(".txt"):
        raise ValueError("Only TXT documents are supported.")

    if not isinstance(file_bytes, bytes):
        raise ValueError("Invalid document data.")

    if len(file_bytes) > MAX_DOCUMENT_SIZE:
        raise ValueError("Document exceeds the 2 MB size limit.")

    title = _validate_text(title, "Document title", 200)
    _validate_access_level(access_level)

    try:
        content = file_bytes.decode("utf-8").strip()
    except UnicodeDecodeError:
        raise ValueError("Document must use UTF-8 encoding.")

    content = _validate_document_content(content)
    chunks = split_document_into_chunks(content)

    document_id = str(uuid.uuid4())
    filename = f"{document_id}.txt"

    MANAGED_DOCUMENTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    storage_path = MANAGED_DOCUMENTS_DIR / filename

    metadata = _build_chunk_metadata_list(
        filename,
        title,
        access_level,
        CURRENT_TENANT,
        "untrusted",
        len(chunks)
    )

    chunk_ids = [
        f"{document_id}_{index}"
        for index in range(len(chunks))
    ]

    storage_path.write_text(content, encoding="utf-8")

    try:
        collection.upsert(
            ids=chunk_ids,
            documents=chunks,
            metadatas=metadata
        )

        with get_db() as connection:
            connection.execute(
                """
                INSERT INTO documents (
                    id,
                    filename,
                    title,
                    access_level,
                    tenant_id,
                    trust_level,
                    storage_path,
                    uploaded_by,
                    is_active,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)
                """,
                (
                    document_id,
                    filename,
                    title,
                    access_level,
                    CURRENT_TENANT,
                    "untrusted",
                    str(storage_path),
                    actor_user_id,
                    utc_now(),
                    utc_now()
                )
            )

            write_audit_log(
                connection,
                actor_user_id,
                "DOCUMENT_UPLOADED",
                "document",
                document_id,
                {
                    "filename": filename,
                    "title": title,
                    "access_level": access_level
                }
            )

    except Exception:
        try:
            collection.delete(ids=chunk_ids)
        except Exception:
            pass

        if storage_path.exists():
            storage_path.unlink()

        raise

    return document_id


# ==================================================
# UPDATE DOCUMENT
# ==================================================

def admin_update_document(
    actor_user_id,
    document_id,
    new_content,
    title,
    access_level,
    collection
):
    require_admin(actor_user_id)

    if collection is None:
        raise ValueError("Knowledge database is unavailable.")

    document = _get_document(actor_user_id, document_id)

    title = _validate_text(title, "Document title", 200)
    new_content = _validate_document_content(new_content)
    _validate_access_level(access_level)

    path = _safe_document_path(document["storage_path"])

    if not path.is_file():
        raise FileNotFoundError("Document file not found.")

    chunks = split_document_into_chunks(new_content)
    old_content = path.read_bytes()

    old_chunks = collection.get(
        where={"filename": document["filename"]},
        include=["documents", "metadatas"]
    )

    chunk_ids = [
        f"{document_id}_{index}"
        for index in range(len(chunks))
    ]

    metadata = _build_chunk_metadata_list(
        document["filename"],
        title,
        access_level,
        document["tenant_id"],
        "untrusted",
        len(chunks)
    )

    try:
        if document["is_active"]:
            _remove_document_chunks(
                collection,
                document["filename"]
            )

            collection.upsert(
                ids=chunk_ids,
                documents=chunks,
                metadatas=metadata
            )

        path.write_text(new_content, encoding="utf-8")

        with get_db() as connection:
            connection.execute(
                """
                UPDATE documents
                SET title = ?,
                    access_level = ?,
                    trust_level = 'untrusted',
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    title,
                    access_level,
                    utc_now(),
                    document_id
                )
            )

            write_audit_log(
                connection,
                actor_user_id,
                "DOCUMENT_UPDATED",
                "document",
                document_id,
                {
                    "title": title,
                    "access_level": access_level,
                    "trust_reset": True
                }
            )

    except Exception:
        try:
            path.write_bytes(old_content)
        except Exception:
            pass

        try:
            _remove_document_chunks(
                collection,
                document["filename"]
            )

            _restore_document_chunks(
                collection,
                old_chunks
            )
        except Exception:
            pass

        raise


# ==================================================
# CHANGE DOCUMENT TRUST LEVEL
# ==================================================

def admin_set_document_trust(
    actor_user_id,
    document_id,
    trust_level,
    collection
):
    require_admin(actor_user_id)

    if collection is None:
        raise ValueError("Knowledge database is unavailable.")

    if trust_level not in VALID_TRUST_LEVELS:
        raise ValueError("Invalid trust level.")

    document = _get_document(actor_user_id, document_id)

    if not document["is_active"]:
        raise ValueError(
            "Activate the document before changing its trust level."
        )

    chunks = collection.get(
        where={"filename": document["filename"]},
        include=["metadatas"]
    )

    ids = chunks.get("ids", [])
    metadatas = chunks.get("metadatas") or []

    if not ids:
        raise ValueError("Document chunks were not found.")

    old_metadatas = [dict(item) for item in metadatas]

    updated_metadata = []

    for metadata in metadatas:
        updated = dict(metadata)
        updated["trust_level"] = trust_level
        updated_metadata.append(updated)

    try:
        collection.update(
            ids=ids,
            metadatas=updated_metadata
        )

        with get_db() as connection:
            connection.execute(
                """
                UPDATE documents
                SET trust_level = ?, updated_at = ?
                WHERE id = ?
                """,
                (trust_level, utc_now(), document_id)
            )

            write_audit_log(
                connection,
                actor_user_id,
                "DOCUMENT_TRUST_CHANGED",
                "document",
                document_id,
                {"trust_level": trust_level}
            )

    except Exception:
        try:
            collection.update(
                ids=ids,
                metadatas=old_metadatas
            )
        except Exception:
            pass

        raise


# ==================================================
# ACTIVATE / DEACTIVATE DOCUMENT
# ==================================================

def admin_set_document_active(
    actor_user_id,
    document_id,
    is_active,
    collection
):
    require_admin(actor_user_id)

    if collection is None:
        raise ValueError("Knowledge database is unavailable.")

    if not isinstance(is_active, bool):
        raise ValueError("Invalid document status.")

    document = _get_document(actor_user_id, document_id)

    if bool(document["is_active"]) == is_active:
        return

    old_chunks = None

    if is_active:
        path = _safe_document_path(document["storage_path"])

        if not path.is_file():
            raise FileNotFoundError("Document file not found.")

        content = path.read_text(encoding="utf-8")
        chunks = split_document_into_chunks(content)

        chunk_ids = [
            f"{document['id']}_{index}"
            for index in range(len(chunks))
        ]

        metadata = _build_chunk_metadata_list(
            document["filename"],
            document["title"],
            document["access_level"],
            document["tenant_id"],
            document["trust_level"],
            len(chunks)
        )

        collection.upsert(
            ids=chunk_ids,
            documents=chunks,
            metadatas=metadata
        )

    else:
        old_chunks = _remove_document_chunks(
            collection,
            document["filename"]
        )

    try:
        with get_db() as connection:
            connection.execute(
                """
                UPDATE documents
                SET is_active = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    1 if is_active else 0,
                    utc_now(),
                    document_id
                )
            )

            write_audit_log(
                connection,
                actor_user_id,
                "DOCUMENT_ACTIVATED"
                if is_active else "DOCUMENT_DEACTIVATED",
                "document",
                document_id
            )

    except Exception:
        if is_active:
            try:
                _remove_document_chunks(
                    collection,
                    document["filename"]
                )
            except Exception:
                pass
        else:
            try:
                _restore_document_chunks(
                    collection,
                    old_chunks
                )
            except Exception:
                pass

        raise


# ==================================================
# DELETE DOCUMENT
# ==================================================

def admin_delete_document(
    actor_user_id,
    document_id,
    collection
):
    require_admin(actor_user_id)

    if collection is None:
        raise ValueError("Knowledge database is unavailable.")

    document = _get_document(actor_user_id, document_id)

    path = _safe_document_path(document["storage_path"])

    old_chunks = collection.get(
        where={"filename": document["filename"]},
        include=["documents", "metadatas"]
    )

    old_content = (
        path.read_bytes()
        if path.is_file()
        else None
    )

    _remove_document_chunks(
        collection,
        document["filename"]
    )

    try:
        with get_db() as connection:
            connection.execute(
                """
                DELETE FROM documents
                WHERE id = ?
                """,
                (document_id,)
            )

            write_audit_log(
                connection,
                actor_user_id,
                "DOCUMENT_DELETED",
                "document",
                document_id,
                {
                    "filename": document["filename"],
                    "title": document["title"]
                }
            )

    except Exception:
        _restore_document_chunks(
            collection,
            old_chunks
        )
        raise

    if path.is_file():
        try:
            path.unlink()
        except OSError:
            pass

    return True
