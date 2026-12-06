"""Who may sign in to the admin: its own accounts in data/admin/users.json, with scrypt-hashed passwords, and a
lock-out after repeated wrong passwords. An account is an Admin (everything) or an Editor (everything but
publishing and people); one from before roles existed is an Admin. The first account is made on the setup page
with a one-time code; the rest are added on the People page, or with: site add-user <email>."""
from __future__ import annotations

import hashlib
import hmac
import os
import re
import secrets
import threading
import time
from pathlib import Path

from ..store import read_json, write_json

MIN_PASSWORD = 10
LOCK_AFTER = 5                                  # wrong passwords in a row
LOCK_FOR = 15 * 60                              # seconds
ROLES = {"admin": "Admin", "editor": "Editor"}


def users(data: Path) -> dict:
    found = read_json(data / "admin" / "users.json")
    return found if isinstance(found, dict) else {}


def _hash(password: str, salt: bytes) -> str:
    return hashlib.scrypt(password.encode(), salt=salt, n=2 ** 14, r=8, p=1, dklen=32).hex()


def _save(data: Path, everyone: dict) -> None:
    write_json(data / "admin" / "users.json", everyone, private=True)


def set_password(data: Path, email: str, password: str, name: str = "", role: str | None = None,
                 temporary: bool = False) -> None:
    """Makes the account or gives it a new password. A temporary password must be changed at the next sign-in.
    Without a role, an account keeps the one it has; a new one is an Admin if it is the first, else an Editor."""
    email = email.strip().lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise ValueError("That doesn't look like an email address.")
    if len(password) < MIN_PASSWORD:
        raise ValueError(f"Use at least {MIN_PASSWORD} characters.")
    everyone = users(data)
    old = everyone.get(email, {})
    role = role or old.get("role") or ("admin" if not everyone else "editor")
    if role not in ROLES:
        raise ValueError("Unknown role.")
    salt = os.urandom(16)
    everyone[email] = {"name": name or old.get("name", ""), "role": role, "salt": salt.hex(),
                       "hash": _hash(password, salt), "temporary": temporary,
                       "set": time.strftime("%Y-%m-%dT%H:%M:%S")}
    _save(data, everyone)


def role(user: dict | None) -> str:
    return (user or {}).get("role", "admin")    # accounts made before roles existed were admins


def _last_admin(everyone: dict, email: str) -> bool:
    return role(everyone[email]) == "admin" and sum(role(u) == "admin" for u in everyone.values()) <= 1


def set_role(data: Path, email: str, new: str) -> None:
    everyone = users(data)
    if email not in everyone or new not in ROLES:
        raise ValueError("No such person or role.")
    if new != "admin" and _last_admin(everyone, email):
        raise ValueError("That is the last admin: make someone else an admin first.")
    everyone[email]["role"] = new
    _save(data, everyone)


def remove(data: Path, email: str) -> None:
    everyone = users(data)
    if email not in everyone:
        return
    if _last_admin(everyone, email):
        raise ValueError("That is the last admin: add another admin first.")
    del everyone[email]
    _save(data, everyone)


def setup_code(data: Path, make: bool = False) -> str | None:
    """While no account exists, a one-time code (shown in the admin's log) lets the first person make theirs.
    It is kept in data/admin/setup-code, readable by its owner only, and goes once anyone has an account."""
    path = data / "admin" / "setup-code"
    if users(data):
        path.unlink(missing_ok=True)
        return None
    if make and not path.is_file():
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
        tmp.write_text("-".join(secrets.token_hex(2) for _ in range(3)), encoding="utf-8")
        tmp.chmod(0o600)
        os.replace(tmp, path)
    return path.read_text(encoding="utf-8").strip() if path.is_file() else None


def check_password(data: Path, email: str, password: str) -> bool:
    user = users(data).get(email.strip().lower())
    try:
        salt, expected = bytes.fromhex(user["salt"]), user["hash"]
    except (TypeError, KeyError, ValueError):   # no such account: take the same time, then say no
        salt, expected = b"0" * 16, ""
    return hmac.compare_digest(_hash(password, salt), expected)


def secret_key(data: Path) -> bytes:
    """The key that signs session cookies, made the first time and kept beside the accounts."""
    path = data / "admin" / "secret.key"
    if not path.is_file():
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
        tmp.write_bytes(secrets.token_bytes(32))
        tmp.chmod(0o600)
        os.replace(tmp, path)
    return path.read_bytes()


class LockOut:
    """Counts wrong passwords per account. The count is kept by the account's name, not by the caller's address:
    behind a tunnel every caller has the same address, and a header saying otherwise can be made up."""

    def __init__(self) -> None:
        self._failed: dict[str, tuple[int, float]] = {}      # account → (wrong passwords, locked until)
        self._guard = threading.Lock()

    def seconds_left(self, account: str) -> int:
        with self._guard:
            _, until = self._failed.get(account, (0, 0.0))
            return max(0, int(until - time.time()))

    def wrong(self, account: str) -> None:
        with self._guard:
            now = time.time()
            if len(self._failed) > 1000:         # made-up account names must not fill the memory
                self._failed = {k: v for k, v in self._failed.items() if v[1] > now}
            count, until = self._failed.get(account, (0, 0.0))
            count = 1 if until and until <= now else count + 1      # a lock that ran out starts a new count
            self._failed[account] = (count, now + LOCK_FOR if count >= LOCK_AFTER else 0.0)

    def right(self, account: str) -> None:
        with self._guard:
            self._failed.pop(account, None)
