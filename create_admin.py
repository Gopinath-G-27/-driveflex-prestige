
import os
import getpass
from werkzeug.security import generate_password_hash
from db import get_db_connection

def create_admin():
    name = "DriveFlex Admin"
    email = "admin@driveflex.in"
    password = getpass.getpass("Enter admin password: ")

    if len(password) < 10:
        print("Password must contain at least 10 characters.")
        return

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT id, role FROM users WHERE email = %s",
            (email,)
        )
        existing = cursor.fetchone()

        password_hash = generate_password_hash(password)

        if existing:
            print("Account already exists.")
            print("Current role:", existing[1] if not isinstance(existing, dict) else existing["role"])
            print("No changes made. Check the account before updating it.")
            return

        cursor.execute(
            """
            INSERT INTO users
            (full_name, email, phone, password_hash, role)
            VALUES (%s, %s, %s, %s, 'admin')
            """,
            (name, email, "9999999999", password_hash)
        )

        connection.commit()
        print("Admin account created successfully!")
        print("Email:", email)

    except Exception as error:
        connection.rollback()
        print("Error:", error)

    finally:
        cursor.close()
        connection.close()

if __name__ == "__main__":
    create_admin()
