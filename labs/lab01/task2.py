users = {
    "sysadmin02": {
        "role": "system_admin",
        "clearance": 4,
        "department": "Infrastructure",
        "active": True,
    },
    "analyst234": {
        "role": "security_analyst",
        "clearance": 3,
        "department": "SOC",
        "active": True,
    },
    "developer567": {
        "role": "developer",
        "clearance": 2,
        "department": "Development",
        "active": True,
    },
    "intern890": {"role": "intern", "clearance": 1, "department": "HR", "active": True},
    "external123": {
        "role": "external",
        "clearance": 1,
        "department": "Vendor",
        "active": False,
    },
}

resources = [
    ("prod_database", 4),
    ("dev_environment", 2),
    ("documentation", 1),
    ("source_code", 3),
    ("server_configs", 4),
    ("test_data", 2),
    ("compliance_docs", 3),
    ("system_logs", 4),
    ("project_files", 2),
    ("public_wiki", 1),
]

security_levels = ("Open", "Internal", "Restricted", "Top Secret")

blocked_users = {"external123", "old_account", "test_user"}


print("Список ресурсів:")
print()

for resource_name, level in resources:
    print(resource_name, "-", security_levels[level - 1])


def check_access(username, resource_level):
    if username not in users:
        return "DENY (User not found)"

    if username in blocked_users:
        return "DENY (User is blocked)"

    if users[username]["active"] is False:
        return "DENY (Account inactive)"

    if users[username]["clearance"] >= resource_level:
        return "ALLOW"

    return "DENY (Insufficient clearance)"


print()
print("Результати перевірки доступу:")
print()

for username in users:
    for resource_name, resource_level in resources:
        result = check_access(username, resource_level)

        print(f"user={username} resource={resource_name} -> {result}")
