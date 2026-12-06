import argparse
import getpass
import re

from sqlalchemy import select

from app.core.db import SessionLocal
from app.core.security import hash_password
from app.models import User

USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,32}$")


def _read_password(value: str | None) -> str:
    password = value or getpass.getpass("Password: ")
    if len(password.encode("utf-8")) < 8:
        raise SystemExit("密码至少 8 字节")
    if len(password.encode("utf-8")) > 72:
        raise SystemExit("密码不能超过 72 字节")
    return password


def create_user(username: str, password: str | None) -> None:
    username = username.lower().strip()
    if not USERNAME_RE.fullmatch(username):
        raise SystemExit("用户名只能是 3–32 位字母、数字、下划线")
    password = _read_password(password)

    db = SessionLocal()
    try:
        if db.scalar(select(User.id).where(User.username == username)):
            raise SystemExit("用户名已存在")
        user = User(
            username=username,
            password_hash=hash_password(password),
            display_name=username,
        )
        db.add(user)
        db.commit()
        print(f"created user: {username}")
    finally:
        db.close()


def reset_password(username: str, password: str | None) -> None:
    username = username.lower().strip()
    password = _read_password(password)

    db = SessionLocal()
    try:
        user = db.scalar(select(User).where(User.username == username))
        if not user:
            raise SystemExit("用户不存在")
        user.password_hash = hash_password(password)
        db.commit()
        print(f"password reset: {username}")
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Survey platform CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    create_parser = sub.add_parser("create-user")
    create_parser.add_argument("--username", required=True)
    create_parser.add_argument("--password")

    reset_parser = sub.add_parser("reset-password")
    reset_parser.add_argument("--username", required=True)
    reset_parser.add_argument("--password")

    args = parser.parse_args()
    if args.command == "create-user":
        create_user(args.username, args.password)
    elif args.command == "reset-password":
        reset_password(args.username, args.password)


if __name__ == "__main__":
    main()
