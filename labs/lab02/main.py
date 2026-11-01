from datetime import timedelta

from labs.lab02.task1 import (
    Admin,
    AuditLog,
    User,
    UserAccount,
)


def main():
    audit_log = AuditLog()

    user = User(
        username="user1",
        email="user1@example.com",
        role="user",
    )

    user.set_password("StrongPass123")

    admin = Admin(
        username="admin",
        email="admin@example.com",
        permissions={"read_logs", "manage_users"},
    )

    admin.set_password("AdminPass123")

    user_account = UserAccount(
        user=user,
        audit_log=audit_log,
    )

    admin_account = UserAccount(
        user=admin,
        audit_log=audit_log,
    )

    print("Звичайний користувач:")
    print(user)
    print()

    print("Адміністратор:")
    print(admin)
    print()

    print("Успішний вхід користувача:")
    print(
        user_account.login(
            "StrongPass123",
            "192.168.1.10",
        )
    )
    print()

    print("Невірний пароль:")
    print(
        admin_account.login(
            "WrongPassword",
            "192.168.1.20",
        )
    )
    print()

    print("Права адміністратора:")

    print(
        "manage_users:",
        admin.has_permission("manage_users"),
    )

    admin.grant_permission("delete_user")

    print(
        "delete_user після grant:",
        admin.has_permission("delete_user"),
    )

    admin.revoke_permission("read_logs")

    print(
        "read_logs після revoke:",
        admin.has_permission("read_logs"),
    )
    print()

    print("Сесія користувача активна:")
    print(user_account.is_authenticated())
    print()

    print("Перевірка таймауту сесії:")

    user_account.session.last_activity = user_account.session.last_activity - timedelta(
        seconds=901
    )

    print(user_account.is_authenticated(timeout_sec=900))
    print()

    user_account.logout()

    print("Після logout:")
    print(user_account.is_authenticated())
    print()

    print("Зміна email через []:")

    user_account["email"] = "newuser@example.com"

    print(user_account["email"])
    print()

    print("Audit log:")

    audit_log.show_all()


if __name__ == "__main__":
    main()
