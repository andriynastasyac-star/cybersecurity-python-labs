import hashlib
import hmac
import os
import re
from dataclasses import dataclass
from datetime import datetime, timezone


class User:
    PBKDF2_ITERATIONS = 100_000

    def __init__(self, username: str, email: str, role: str, active: bool = True):
        self.username = username
        self.email = email
        self.role = role
        self.active = active

        self._password_hash = None
        self._password_salt = None

    @property
    def email(self):
        return self._email

    @email.setter
    def email(self, value):
        email_pattern = r"^[A-Za-z][A-Za-z0-9._-]{2,63}@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"

        if not re.fullmatch(email_pattern, value):
            raise ValueError("Некоректний формат email")

        self._email = value

    def set_password(self, password: str):
        if not password:
            raise ValueError("Пароль не може бути порожнім")

        self._password_salt = os.urandom(16)

        self._password_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode(),
            self._password_salt,
            self.PBKDF2_ITERATIONS,
        )

    def check_password(self, password: str) -> bool:
        if self._password_hash is None or self._password_salt is None:
            return False

        entered_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode(),
            self._password_salt,
            self.PBKDF2_ITERATIONS,
        )

        return hmac.compare_digest(
            self._password_hash,
            entered_hash,
        )

    def deactivate(self):
        self.active = False

    def __str__(self):
        return (
            f"User(username={self.username}, "
            f"email={self.email}, "
            f"role={self.role}, "
            f"active={self.active})"
        )


class Admin(User):
    def __init__(
        self,
        username: str,
        email: str,
        permissions=None,
        active: bool = True,
    ):
        super().__init__(username=username, email=email, role="admin", active=active)
        self.permissions = set(permissions or [])

    def grant_permission(self, permission: str):
        self.permissions.add(permission)

    def revoke_permission(self, permission: str):
        self.permissions.discard(permission)

    def has_permission(self, permission: str) -> bool:
        return permission in self.permissions

    def __str__(self):
        return (
            f"Admin(username={self.username}, "
            f"email={self.email}, "
            f"active={self.active}, "
            f"permissions={sorted(self.permissions)})"
        )


class Session:
    def __init__(self, ip: str):
        self.ip = ip
        self.login_time = datetime.now(timezone.utc)
        self.last_activity = self.login_time

    def touch(self):
        self.last_activity = datetime.now(timezone.utc)

    def is_active(self, timeout_sec: int) -> bool:
        current_time = datetime.now(timezone.utc)
        inactive_time = current_time - self.last_activity

        return inactive_time.total_seconds() < timeout_sec


@dataclass
class AuditRecord:
    timestamp: datetime
    username: str
    action: str


class AuditLog:
    def __init__(self):
        self.logs = []

    def add_log(self, username: str, action: str):
        record = AuditRecord(
            timestamp=datetime.now(timezone.utc),
            username=username,
            action=action,
        )

        self.logs.append(record)

    def show_all(self):
        for record in self.logs:
            print(f"{record.timestamp} | {record.username} | {record.action}")


class UserAccount:
    def __init__(self, user: User, audit_log: AuditLog):
        self.user = user
        self.audit_log = audit_log
        self.session = None

    def login(self, password: str, ip: str) -> bool:
        if not self.user.active:
            self.audit_log.add_log(
                self.user.username,
                "login denied: account inactive",
            )
            return False

        if not self.user.check_password(password):
            self.audit_log.add_log(
                self.user.username,
                "login denied: incorrect password",
            )
            return False

        self.session = Session(ip)

        self.audit_log.add_log(
            self.user.username,
            f"login successful from {ip}",
        )

        return True

    def is_authenticated(self, timeout_sec: int = 900) -> bool:
        if self.session is None:
            return False

        return self.session.is_active(timeout_sec)

    def logout(self):
        if self.session is not None:
            self.audit_log.add_log(
                self.user.username,
                "logout",
            )

        self.session = None

    def __getitem__(self, key):
        return getattr(self.user, key)

    def __setitem__(self, key, value):
        setattr(self.user, key, value)
