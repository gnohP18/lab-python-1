import argparse
from getpass import getpass

from sqlalchemy import select

from app.database import SessionLocal
from app.models import User
from app.security import hash_password


def main() -> None:
    parser = argparse.ArgumentParser(description="Create the first admin account.")
    parser.add_argument("--email", required=True)
    parser.add_argument("--username", required=True)
    parser.add_argument("--first-name", required=True)
    parser.add_argument("--last-name", required=True)
    args = parser.parse_args()
    password = getpass("Password (at least 8 characters): ")
    if len(password) < 8:
        parser.error("The password must have at least 8 characters.")
    with SessionLocal() as db:
        if db.scalar(select(User.id).limit(1)) is not None:
            parser.error("An account already exists. Create the admin before opening registration.")
        user = User(
            email=args.email.lower(),
            username=args.username,
            first_name=args.first_name,
            last_name=args.last_name,
            hashed_password=hash_password(password),
            is_admin=True,
        )
        db.add(user)
        db.commit()
    print("Admin account created.")


if __name__ == "__main__":
    main()
