import os
import random
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
from shared.student import GROUP_NAME, STUDENT_NAME, VARIANT_NUMBER

passwords = [
    "Hello123!",
    "simple",
    "CompL3x@Pass",
    "password",
    "Str0ng#2023",
    "weak",
    "MySecur3!",
    "12345",
    "Advanced@1",
    "basic",
]

criteria = {
    "min_length": 10,
    "require_digits": True,
    "require_upper": True,
    "require_special": True,
}

forbidden_passwords = {"password", "simple", "weak", "basic", "12345", "hello"}

random_indexes = random.sample(range(len(passwords)), 3)

for index in random_indexes:
    passwords.append(passwords[index])


def analyze_password(password, all_passwords):
    password_rate = 0

    if len(password) >= criteria["min_length"]:
        password_rate += 1

    if any(char.isdigit() for char in password):
        password_rate += 1

    if any(char.isupper() for char in password):
        password_rate += 1

    if any(char.islower() for char in password):
        password_rate += 1

    if any(not char.isalnum() for char in password):
        password_rate += 1

    if password.lower() in forbidden_passwords:
        password_level = "Заборонений"

    elif password_rate <= 2:
        password_level = "Слабкий"

    elif password_rate == 3:
        password_level = "Середній"

    elif password_rate == 4:
        password_level = "Сильний"

    elif (
        password_rate == 5
        and len(password) >= criteria["min_length"] + 4
        and all_passwords.count(password) == 1
    ):
        password_level = "Дуже сильний"

    else:
        password_level = "Сильний"

    return password_level


print("Студент:", STUDENT_NAME)
print("Група:", GROUP_NAME)
print("Варіант:", VARIANT_NUMBER)
print()

print("Результати аналізу паролів:")


for password in passwords:
    result = analyze_password(password, passwords)
    print(password, "-", result)
