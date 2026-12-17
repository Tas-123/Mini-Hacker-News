from getpass import getpass
import os

from sqlalchemy import or_, select

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.user import User


def create_or_promote_admin(email: str, username: str, password: str) -> str:
    """Idempotently create or update an admin user without hardcoding credentials."""
    normalized_email = email.strip().lower()
    normalized_username = username.strip()

    if not normalized_email or not normalized_username or len(password) < 8:
        raise ValueError("Email, username, and a password of at least 8 characters are required.")

    db = SessionLocal()
    try:
        user = db.scalar(
            select(User).where(
                or_(User.email == normalized_email, User.username == normalized_username)
            )
        )
        if user is None:
            user = User(
                email=normalized_email,
                username=normalized_username,
                hashed_password=hash_password(password),
                role="admin",
                is_active=True,
            )
            db.add(user)
            db.commit()
            return f"Created admin user '{normalized_username}'."

        user.email = normalized_email
        user.username = normalized_username
        user.hashed_password = hash_password(password)
        user.role = "admin"
        user.is_active = True
        db.commit()
        return f"Updated admin user '{normalized_username}'."
    finally:
        db.close()


def main() -> None:
    email = os.environ.get("ADMIN_EMAIL") or input("Admin email: ")
    username = os.environ.get("ADMIN_USERNAME") or input("Admin username: ")
    password = os.environ.get("ADMIN_PASSWORD") or getpass("Admin password (min 8 chars): ")
    result = create_or_promote_admin(email=email, username=username, password=password)
    print(result)


if __name__ == "__main__":
    main()

