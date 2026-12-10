
import json
import uuid
from pathlib import Path

import chromadb
import streamlit as st

from admin import (
    admin_list_users,
    admin_create_user,
    admin_update_user,
    admin_change_role,
    admin_set_user_active,
    admin_reset_password,
    admin_get_audit_logs,
    admin_list_documents,
    admin_get_document,
    admin_upload_document,
    admin_update_document,
    admin_set_document_trust,
    admin_set_document_active,
    admin_delete_document,
)
from auth import (
    authenticate_user,
    create_session,
    get_session_user,
    revoke_session,
)
from database import get_db, initialize_database, utc_now
from llm import generate_answer
from retrieve import retrieve_documents, build_context


# ==================================================
# INITIALIZATION
# ==================================================

st.set_page_config(
    page_title="SentinelRAG",
    layout="wide"
)

BASE_DIR = Path(__file__).resolve().parent.parent
DB_DIR = BASE_DIR / "chroma_db"

initialize_database()

client = chromadb.PersistentClient(path=str(DB_DIR))

try:
    collection = client.get_collection(
        name="northwind_documents"
    )
except Exception:
    collection = None


# ==================================================
# DATABASE HELPERS
# ==================================================

def record_audit(
    actor_user_id,
    action,
    target_type=None,
    target_id=None,
    details=None
):
    with get_db() as connection:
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


def render_records(records):
    if not records:
        st.info("No records available.")
        return

    for index, record in enumerate(records, start=1):
        with st.expander(f"Record {index}"):
            for key, value in record.items():
                st.write(f"**{key}:** {value}")


def load_latest_chat(user_id):
    with get_db() as connection:
        latest = connection.execute(
            """
            SELECT conversation_id
            FROM chat_messages
            WHERE user_id = ?
            ORDER BY created_at DESC
            LIMIT 1
            """,
            (user_id,)
        ).fetchone()

        if latest is None:
            return str(uuid.uuid4()), []

        conversation_id = latest["conversation_id"]

        rows = connection.execute(
            """
            SELECT message_role, content
            FROM chat_messages
            WHERE user_id = ?
              AND conversation_id = ?
            ORDER BY created_at ASC
            """,
            (user_id, conversation_id)
        ).fetchall()

    messages = [
        {
            "role": row["message_role"],
            "content": row["content"]
        }
        for row in rows
    ]

    return conversation_id, messages


def save_chat_message(
    user_id,
    conversation_id,
    message_role,
    content
):
    with get_db() as connection:
        connection.execute(
            """
            INSERT INTO chat_messages (
                id,
                user_id,
                conversation_id,
                message_role,
                content,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                str(uuid.uuid4()),
                user_id,
                conversation_id,
                message_role,
                content,
                utc_now()
            )
        )


# ==================================================
# SESSION MANAGEMENT
# ==================================================

if "session_token" not in st.session_state:
    st.session_state.session_token = None

if "messages" not in st.session_state:
    st.session_state.messages = []

if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = None


def logout():
    token = st.session_state.get("session_token")

    if token:
        user = get_session_user(token)

        if user:
            record_audit(
                user["id"],
                "USER_LOGOUT",
                "user",
                user["id"]
            )

        revoke_session(token)

    st.session_state.session_token = None
    st.session_state.messages = []
    st.session_state.conversation_id = None


current_user = None

if st.session_state.session_token:
    current_user = get_session_user(
        st.session_state.session_token
    )

    if current_user is None:
        st.session_state.session_token = None
        st.session_state.messages = []
        st.session_state.conversation_id = None


# ==================================================
# LOGIN PAGE
# ==================================================

if current_user is None:

    st.title("SentinelRAG")
    st.caption("Secure AI Knowledge Retrieval")

    st.subheader("Login to your account")

    with st.form("login_form"):

        username = st.text_input("Username")

        password = st.text_input(
            "Password",
            type="password"
        )

        login_clicked = st.form_submit_button(
            "Login",
            use_container_width=True
        )

    if login_clicked:

        user = authenticate_user(
            username,
            password
        )

        if user is None:

            record_audit(
                None,
                "LOGIN_FAILED",
                "user",
                None,
                {
                    "username": username.strip().lower()
                }
            )

            st.error(
                "Invalid username or password, "
                "or your account is inactive."
            )

        else:

            token = create_session(user["id"])

            st.session_state.session_token = token

            record_audit(
                user["id"],
                "LOGIN_SUCCESS",
                "user",
                user["id"]
            )

            (
                st.session_state.conversation_id,
                st.session_state.messages
            ) = load_latest_chat(user["id"])

            st.rerun()

    st.info(
        "Use the account credentials provided by "
        "your SentinelRAG administrator."
    )

    st.stop()


# ==================================================
# AUTHENTICATED APPLICATION
# ==================================================

st.title("SentinelRAG")
st.caption("Secure AI Knowledge Retrieval")

with st.sidebar:

    st.subheader("Account")

    st.write("**Name:**", current_user["full_name"])
    st.write("**Username:**", current_user["username"])
    st.write("**Role:**", current_user["role"])

    st.divider()

    if st.button(
        "Logout",
        use_container_width=True
    ):
        logout()
        st.rerun()


# ==================================================
# ADMIN DASHBOARD
# ==================================================

if current_user["role"] == "Admin":

    st.header("Admin Dashboard")

    st.caption(
        "Manage users, documents, permissions "
        "and system activity."
    )

    actor_id = current_user["id"]

    users = admin_list_users(actor_id)

    total_users = len(users)

    active_users = sum(
        1 for user in users if user["is_active"]
    )

    employee_count = sum(
        1 for user in users
        if user["role"] == "Employee"
    )

    hr_count = sum(
        1 for user in users
        if user["role"] == "HR"
    )

    documents = admin_list_documents(actor_id)

    total_documents = len(documents)

    active_documents = sum(
        1 for document in documents
        if document["is_active"]
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Users", total_users)
    col2.metric("Active Users", active_users)
    col3.metric("Employees", employee_count)
    col4.metric("HR Accounts", hr_count)

    col5, col6 = st.columns(2)

    col5.metric("Total Documents", total_documents)
    col6.metric("Active Documents", active_documents)

    st.divider()

    (
        tab_overview,
        tab_create,
        tab_manage,
        tab_documents,
        tab_history,
        tab_logs
    ) = st.tabs([
        "Overview",
        "Create User",
        "Manage Users",
        "Document Management",
        "Chat History",
        "Audit Logs"
    ])

    # ==================================================
    # OVERVIEW
    # ==================================================

    with tab_overview:

        st.subheader("Registered Users")

        display_users = [
            {
                "Username": user["username"],
                "Full Name": user["full_name"],
                "Email": user["email"] or "-",
                "Role": user["role"],
                "Status": (
                    "Active"
                    if user["is_active"]
                    else "Inactive"
                ),
                "Created": user["created_at"]
            }
            for user in users
        ]

        render_records(display_users)

        st.divider()

        st.subheader("Managed Documents")

        display_documents = [
            {
                "Title": document["title"],
                "Access": document["access_level"],
                "Trust": document["trust_level"],
                "Status": (
                    "Active"
                    if document["is_active"]
                    else "Inactive"
                )
            }
            for document in documents
        ]

        render_records(display_documents)

    # ==================================================
    # CREATE USER
    # ==================================================

    with tab_create:

        st.subheader("Create New Account")

        with st.form("create_user_form"):

            new_username = st.text_input("Username")
            new_full_name = st.text_input("Full Name")
            new_email = st.text_input("Email (optional)")

            new_role = st.selectbox(
                "Assign Role",
                ["Employee", "HR", "Admin"]
            )

            new_password = st.text_input(
                "Temporary Password",
                type="password"
            )

            confirm_password = st.text_input(
                "Confirm Password",
                type="password"
            )

            create_clicked = st.form_submit_button(
                "Create Account"
            )

        if create_clicked:

            if new_password != confirm_password:
                st.error("Passwords do not match.")

            else:

                try:
                    created_id = admin_create_user(
                        actor_id,
                        new_username,
                        new_password,
                        new_full_name,
                        new_role,
                        new_email
                    )

                    st.success(
                        f"Account created successfully. "
                        f"User ID: {created_id}"
                    )

                    st.rerun()

                except (ValueError, PermissionError) as error:
                    st.error(str(error))

                except Exception:
                    st.error(
                        "Could not create account. "
                        "Check username and email uniqueness."
                    )

    # ==================================================
    # MANAGE USERS
    # ==================================================

    with tab_manage:

        st.subheader("Manage Existing Accounts")

        other_users = [
            user for user in users
            if user["id"] != actor_id
        ]

        if not other_users:

            st.info("No other accounts are available.")

        else:

            user_options = {
                (
                    f'{user["username"]} '
                    f'({user["role"]})'
                ): user["id"]
                for user in other_users
            }

            selected_label = st.selectbox(
                "Select Account",
                list(user_options.keys())
            )

            target_id = user_options[selected_label]

            target_user = next(
                user for user in other_users
                if user["id"] == target_id
            )

            st.write(
                "**Current status:**",
                "Active" if target_user["is_active"]
                else "Inactive"
            )

            st.divider()

            st.markdown("#### Update User Details")

            with st.form("update_user_form"):

                edit_name = st.text_input(
                    "Full Name",
                    value=target_user["full_name"]
                )

                edit_email = st.text_input(
                    "Email",
                    value=target_user["email"] or ""
                )

                update_clicked = st.form_submit_button(
                    "Update Details"
                )

            if update_clicked:

                try:
                    admin_update_user(
                        actor_id,
                        target_id,
                        edit_name,
                        edit_email
                    )

                    st.success("User details updated.")
                    st.rerun()

                except Exception as error:
                    st.error(str(error))

            st.divider()

            st.markdown("#### Change User Role")

            with st.form("change_role_form"):

                selected_role = st.selectbox(
                    "New Role",
                    ["Employee", "HR", "Admin"],
                    index=[
                        "Employee",
                        "HR",
                        "Admin"
                    ].index(target_user["role"])
                )

                role_clicked = st.form_submit_button(
                    "Update Role"
                )

            if role_clicked:

                try:
                    admin_change_role(
                        actor_id,
                        target_id,
                        selected_role
                    )

                    st.success("User role updated.")
                    st.rerun()

                except Exception as error:
                    st.error(str(error))

            st.divider()

            st.markdown("#### Account Status")

            if target_user["is_active"]:

                if st.button("Deactivate Account"):

                    try:
                        admin_set_user_active(
                            actor_id,
                            target_id,
                            False
                        )

                        st.success(
                            "Account deactivated and "
                            "existing sessions revoked."
                        )

                        st.rerun()

                    except Exception as error:
                        st.error(str(error))

            else:

                if st.button("Activate Account"):

                    try:
                        admin_set_user_active(
                            actor_id,
                            target_id,
                            True
                        )

                        st.success("Account activated.")
                        st.rerun()

                    except Exception as error:
                        st.error(str(error))

            st.divider()

            st.markdown("#### Reset User Password")

            with st.form("reset_password_form"):

                reset_password = st.text_input(
                    "New Password",
                    type="password"
                )

                reset_confirm = st.text_input(
                    "Confirm New Password",
                    type="password"
                )

                reset_clicked = st.form_submit_button(
                    "Reset Password"
                )

            if reset_clicked:

                if reset_password != reset_confirm:
                    st.error("Passwords do not match.")

                else:

                    try:
                        admin_reset_password(
                            actor_id,
                            target_id,
                            reset_password
                        )

                        st.success(
                            "Password reset successfully. "
                            "Existing sessions revoked."
                        )

                    except Exception as error:
                        st.error(str(error))

    # ==================================================
    # DOCUMENT MANAGEMENT
    # ==================================================

    with tab_documents:

        st.subheader("Document Management")

        if collection is None:

            st.error(
                "Knowledge database is unavailable. "
                "Document operations cannot continue."
            )

        else:

            # ------------------------------------------
            # UPLOAD DOCUMENT
            # ------------------------------------------

            st.markdown("#### Upload New Document")

            with st.form("upload_document_form"):

                uploaded_file = st.file_uploader(
                    "Choose a TXT document",
                    type=["txt"]
                )

                document_title = st.text_input(
                    "Document Title"
                )

                document_access = st.selectbox(
                    "Access Level",
                    ["Employee", "HR"]
                )

                upload_clicked = st.form_submit_button(
                    "Upload Document"
                )

            if upload_clicked:

                if uploaded_file is None:

                    st.error("Select a TXT document first.")

                else:

                    try:
                        document_id = admin_upload_document(
                            actor_id,
                            uploaded_file.name,
                            uploaded_file.getvalue(),
                            document_title,
                            document_access,
                            collection
                        )

                        st.success(
                            "Document uploaded successfully. "
                            f"ID: {document_id}. "
                            "It is untrusted by default."
                        )

                        st.rerun()

                    except Exception as error:
                        st.error(str(error))

            st.divider()

            # ------------------------------------------
            # DOCUMENT LIST
            # ------------------------------------------

            st.markdown("#### Existing Documents")

            documents = admin_list_documents(actor_id)

            if not documents:

                st.info("No managed documents found.")

            else:

                document_options = {
                    (
                        f'{document["title"]} '
                        f'({document["access_level"]})'
                    ): document["id"]
                    for document in documents
                }

                selected_document_label = st.selectbox(
                    "Select Document",
                    list(document_options.keys())
                )

                selected_document_id = document_options[
                    selected_document_label
                ]

                selected_document = next(
                    document for document in documents
                    if document["id"] == selected_document_id
                )

                st.write(
                    "**Filename:**",
                    selected_document["filename"]
                )

                st.write(
                    "**Access Level:**",
                    selected_document["access_level"]
                )

                st.write(
                    "**Trust Level:**",
                    selected_document["trust_level"]
                )

                st.write(
                    "**Status:**",
                    "Active"
                    if selected_document["is_active"]
                    else "Inactive"
                )

                st.divider()

                # --------------------------------------
                # VIEW AND EDIT DOCUMENT
                # --------------------------------------

                st.markdown("#### View / Edit Document")

                try:
                    document_data = admin_get_document(
                        actor_id,
                        selected_document_id
                    )

                    with st.form("edit_document_form"):

                        edit_title = st.text_input(
                            "Document Title",
                            value=document_data["title"]
                        )

                        edit_access = st.selectbox(
                            "Access Level",
                            ["Employee", "HR"],
                            index=[
                                "Employee",
                                "HR"
                            ].index(
                                document_data["access_level"]
                            )
                        )

                        edit_content = st.text_area(
                            "Document Content",
                            value=document_data["content"],
                            height=250
                        )

                        edit_clicked = st.form_submit_button(
                            "Save Document Changes"
                        )

                    if edit_clicked:

                        try:
                            admin_update_document(
                                actor_id,
                                selected_document_id,
                                edit_content,
                                edit_title,
                                edit_access,
                                collection
                            )

                            st.success(
                                "Document updated. "
                                "Its trust level has been reset "
                                "to untrusted."
                            )

                            st.rerun()

                        except Exception as error:
                            st.error(str(error))

                except Exception as error:
                    st.error(str(error))

                st.divider()

                # --------------------------------------
                # TRUST LEVEL
                # --------------------------------------

                st.markdown("#### Document Trust Level")

                if not selected_document["is_active"]:

                    st.info(
                        "Activate this document before "
                        "changing its trust level."
                    )

                else:

                    new_trust = st.selectbox(
                        "Select Trust Level",
                        ["untrusted", "trusted"],
                        index=[
                            "untrusted",
                            "trusted"
                        ].index(
                            selected_document["trust_level"]
                        )
                    )

                    if st.button("Update Trust Level"):

                        try:
                            admin_set_document_trust(
                                actor_id,
                                selected_document_id,
                                new_trust,
                                collection
                            )

                            st.success(
                                f"Trust level changed to {new_trust}."
                            )

                            st.rerun()

                        except Exception as error:
                            st.error(str(error))

                st.divider()

                # --------------------------------------
                # ACTIVATE / DEACTIVATE
                # --------------------------------------

                st.markdown("#### Document Status")

                if selected_document["is_active"]:

                    if st.button("Deactivate Document"):

                        try:
                            admin_set_document_active(
                                actor_id,
                                selected_document_id,
                                False,
                                collection
                            )

                            st.success(
                                "Document deactivated and "
                                "removed from retrieval."
                            )

                            st.rerun()

                        except Exception as error:
                            st.error(str(error))

                else:

                    if st.button("Activate Document"):

                        try:
                            admin_set_document_active(
                                actor_id,
                                selected_document_id,
                                True,
                                collection
                            )

                            st.success(
                                "Document activated. "
                                "Its current trust level is preserved."
                            )

                            st.rerun()

                        except Exception as error:
                            st.error(str(error))

                st.divider()

                # --------------------------------------
                # DELETE DOCUMENT
                # --------------------------------------

                st.markdown("#### Delete Document")

                confirm_delete = st.checkbox(
                    "I understand that deleting this document "
                    "will remove its managed record and chunks."
                )

                if st.button(
                    "Delete Document",
                    disabled=not confirm_delete
                ):

                    try:
                        admin_delete_document(
                            actor_id,
                            selected_document_id,
                            collection
                        )

                        st.success("Document deleted.")
                        st.rerun()

                    except Exception as error:
                        st.error(str(error))

    # ==================================================
    # CHAT HISTORY
    # ==================================================

    with tab_history:

        st.subheader("User Chat History")

        with get_db() as connection:

            history_rows = connection.execute(
                """
                SELECT
                    users.username,
                    users.role,
                    chat_messages.conversation_id,
                    chat_messages.message_role,
                    chat_messages.content,
                    chat_messages.created_at
                FROM chat_messages
                JOIN users
                    ON users.id = chat_messages.user_id
                ORDER BY chat_messages.created_at DESC
                LIMIT 500
                """
            ).fetchall()

        render_records([
            dict(row) for row in history_rows
        ])

    # ==================================================
    # AUDIT LOGS
    # ==================================================

    with tab_logs:

        st.subheader("System Audit Logs")

        logs = admin_get_audit_logs(
            actor_id,
            limit=500
        )

        render_records(logs)


# ==================================================
# EMPLOYEE AND HR CHAT
# ==================================================

else:

    st.header("Company Knowledge Assistant")

    if current_user["role"] == "HR":

        st.caption(
            "HR access: Employee and HR authorized documents."
        )

    else:

        st.caption(
            "Employee access: Employee authorized documents."
        )

    with st.sidebar:

        if st.button(
            "New Chat",
            use_container_width=True
        ):

            st.session_state.messages = []

            st.session_state.conversation_id = str(
                uuid.uuid4()
            )

            st.rerun()

    if st.session_state.conversation_id is None:

        (
            st.session_state.conversation_id,
            st.session_state.messages
        ) = load_latest_chat(current_user["id"])

    for message in st.session_state.messages:

        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    question = st.chat_input(
        "Ask a question about company policies..."
    )

    if question:

        conversation_id = st.session_state.conversation_id

        st.session_state.messages.append(
            {
                "role": "user",
                "content": question
            }
        )

        save_chat_message(
            current_user["id"],
            conversation_id,
            "user",
            question
        )

        record_audit(
            current_user["id"],
            "CHAT_QUESTION",
            "conversation",
            conversation_id,
            {"question_length": len(question)}
        )

        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):

            with st.spinner(
                "Searching authorized company documents..."
            ):

                try:

                    if collection is None:

                        answer = (
                            "The knowledge database is not "
                            "available. Please contact the "
                            "administrator."
                        )

                    else:

                        retrieved_documents = retrieve_documents(
                            query=question,
                            user_role=current_user["role"],
                            collection=collection,
                            limit=4
                        )

                        if not retrieved_documents:

                            answer = (
                                "Information not found in "
                                "the authorized company documents."
                            )

                        else:

                            context = build_context(
                                retrieved_documents
                            )

                            answer = generate_answer(
                                question,
                                context
                            )

                    st.markdown(answer)

                except PermissionError:

                    answer = "Access denied: Invalid user role."

                    st.error(answer)

                except Exception:

                    answer = (
                        "SentinelRAG could not process "
                        "this request. Please try again "
                        "or contact the administrator."
                    )

                    st.error(answer)

        st.session_state.messages.append(
            {
                "role": "assistant",
                "content": answer
            }
        )

        save_chat_message(
            current_user["id"],
            conversation_id,
            "assistant",
            answer
        )

        record_audit(
            current_user["id"],
            "CHAT_RESPONSE",
            "conversation",
            conversation_id
        )
