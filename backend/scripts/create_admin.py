import getpass
import sys
from pathlib import Path

from sqlalchemy import or_

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT_DIR))

from app.database import SessionLocal  # noqa: E402
from app.models import User  # noqa: E402
from app.security import hash_password  # noqa: E402


def prompt_required(label: str, secret: bool = False) -> str:
    while True:
        value = getpass.getpass(f"{label}: ") if secret else input(f"{label}: ")
        value = value.strip()
        if value:
            return value
        print(f"{label} is required.")


def main() -> None:
    username = prompt_required("Username")
    email = prompt_required("Email")
    password = prompt_required("Password", secret=True)

    with SessionLocal() as db:
        existing = db.query(User).filter(or_(User.username == username, User.email == email)).all()

        username_user = next((user for user in existing if user.username == username), None)
        email_user = next((user for user in existing if user.email == email), None)

        if username_user is not None and email_user is not None and username_user.id != email_user.id:
            raise SystemExit("Username and email belong to different existing users. Admin was not created.")

        user = username_user or email_user
        if user is None:
            user = User(
                username=username,
                email=email,
                password_hash=hash_password(password),
                is_active=True,
                is_admin=True,
            )
            db.add(user)
            action = "created"
        else:
            user.username = username
            user.email = email
            user.password_hash = hash_password(password)
            user.is_active = True
            user.is_admin = True
            action = "updated"

        db.commit()
        db.refresh(user)
        print(f"Admin {action}: id={user.id} username={user.username} email={user.email}")


if __name__ == "__main__":
    main()
