"""Create the first local admin without putting a password in source control."""

import argparse
from getpass import getpass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import engine
from app.models import User
from app.security import hash_password


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a SparkWatch admin")
    parser.add_argument("--email", required=True)
    parser.add_argument("--name", default="Demo Admin")
    args = parser.parse_args()
    email = args.email.strip().lower()
    if "@" not in email:
        parser.error("Enter a valid email address")
    password = getpass("New admin password (at least 8 characters): ")
    if len(password) < 8:
        parser.error("Password must have at least 8 characters")

    with Session(engine) as session:
        if session.scalar(select(User.id).where(User.email == email)) is not None:
            parser.error("This email already has an account")
        session.add(
            User(
                name=args.name.strip(),
                email=email,
                password_hash=hash_password(password),
                role="admin",
            )
        )
        session.commit()
    print("Admin created. Use the email and password to log in at /docs.")


if __name__ == "__main__":
    main()
