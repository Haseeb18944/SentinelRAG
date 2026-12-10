
from getpass import getpass

from auth import create_user
from database import get_db, initialize_database


def admin_already_exists():
    with get_db() as connection:
        result = connection.execute(
            """
            SELECT COUNT(*) AS total
            FROM users
            WHERE role = 'Admin'
            """
        ).fetchone()

    return result["total"] > 0


def main():
    print()
    print("===== SentinelRAG Admin Setup =====")
    print()

    initialize_database()

    if admin_already_exists():
        print("An Admin account already exists.")
        print("No changes have been made.")
        return

    username = input("Admin username: ").strip()
    full_name = input("Admin full name: ").strip()
    email = input("Admin email (optional): ").strip() or None

    if not username or not full_name:
        print("Username and full name are required.")
        return

    password = getpass(
        "Admin password (minimum 12 characters): "
    )

    confirm_password = getpass(
        "Confirm admin password: "
    )

    if password != confirm_password:
        print("Passwords do not match.")
        return

    if len(password) < 12:
        print("Password must contain at least 12 characters.")
        return

    try:
        user_id = create_user(
            username=username,
            password=password,
            full_name=full_name,
            role="Admin",
            email=email
        )

        print()
        print("Admin account created successfully.")
        print("Username:", username.lower())
        print("User ID:", user_id)

    except ValueError as error:
        print("Setup failed:", error)

    except Exception as error:
        print("Could not create Admin account.")
        print("Details:", error)


if __name__ == "__main__":
    main()
