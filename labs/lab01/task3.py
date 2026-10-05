import csv
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from functools import wraps

# Додаємо корінь проєкту до шляхів Python,
# щоб можна було імпортувати shared.student
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from shared.student import GROUP_NAME, STUDENT_NAME, VARIANT_NUMBER

# --------------------------------------------------
# НАЛАШТУВАННЯ
# --------------------------------------------------

MIN_PASSWORD_LENGTH = 10

# Персональна сіль.
# Наприклад, варіант 2 -> "00002"
salt = str(VARIANT_NUMBER).zfill(5)


data_path = os.path.join(os.path.dirname(__file__), "data")

os.makedirs(data_path, exist_ok=True)


# Шлях до users.csv
csv_path = os.path.join(data_path, "users.csv")

# Шлях до log.json
log_path = os.path.join(data_path, "log.json")


# --------------------------------------------------
# ВЛАСНИЙ ВИНЯТОК
# --------------------------------------------------


class ValidationError(Exception):
    pass


# --------------------------------------------------
# ХЕШУВАННЯ
# --------------------------------------------------


def generate_hash(password: str, salt: str = "00000") -> str:

    # Перевірка, чи пароль або сіль не порожні
    if not password or not salt:
        raise ValueError("Пароль або сіль не можуть бути порожніми")

    # Перевірка мінімальної довжини пароля
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValidationError("Пароль повинен містити мінімум 10 символів")

    # Об'єднуємо пароль із сіллю
    # та перетворюємо рядок у байти
    data = (password + salt).encode()

    # Створюємо SHA3-224 хеш
    hash_value = hashlib.sha3_224(data).hexdigest()

    return hash_value


# --------------------------------------------------
# КОРИСТУВАЧІ ДЛЯ РЕЄСТРАЦІЇ
# --------------------------------------------------

users_to_register = (
    ("admin", "StrongPass123"),
    ("user1", "SecurePass456"),
    ("user2", "AnotherPass789"),
    ("user3", "CyberPass2026"),
    ("user4", "PasswordTest10"),
    ("user5", "Security1234"),
    ("user6", "PythonPass777"),
    ("user7", "NetworkPass55"),
    ("user8", "DatabasePass9"),
    ("user9", "FinalPass2026"),
)


# --------------------------------------------------
# СТВОРЕННЯ ОДНОГО КОРИСТУВАЧА
# --------------------------------------------------


def create_user(username, password):

    hash_value = generate_hash(password, salt)

    return username, hash_value


# --------------------------------------------------
# СТВОРЕННЯ БАЗИ КОРИСТУВАЧІВ
# --------------------------------------------------


def create_users(users_list):

    users_db = []

    for username, password in users_list:
        user = create_user(username, password)

        users_db.append(user)

    # Записуємо базу у CSV
    with open(csv_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)

        # Заголовок
        writer.writerow(["username", "hash"])

        # Дані користувачів
        writer.writerows(users_db)

    return users_db


# --------------------------------------------------
# ЧИТАННЯ БАЗИ З CSV
# --------------------------------------------------


def read_users():

    with open(csv_path, "r", newline="", encoding="utf-8") as file:
        reader = csv.reader(file)

        # Пропускаємо заголовок
        next(reader)

        loaded_users = list(reader)

    return loaded_users


# --------------------------------------------------
# ДЕКОРАТОР ЛОГУВАННЯ
# --------------------------------------------------


def log_event(func):

    @wraps(func)
    def wrapper(*args, **kwargs):

        try:
            result = func(*args, **kwargs)

            event_result = "success" if result else "failure"

        except Exception:
            event_result = "failure"

            # Записуємо подію навіть при помилці
            event = {
                "event": "login",
                "user": args[0] if args else "",
                "result": event_result,
                "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
                # Пароль спеціально не записуємо
                "args": [args[0]] if args else [],
                "kwargs": {},
            }

            save_log(event)

            # Передаємо помилку далі
            raise

        event = {
            "event": "login",
            "user": (args[0] if args else ""),
            "result": event_result,
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
            # Не записуємо пароль у журнал
            "args": [args[0]] if args else [],
            "kwargs": {},
        }

        save_log(event)

        return result

    return wrapper


# --------------------------------------------------
# ЗАПИС ПОДІЇ У JSON
# --------------------------------------------------


def save_log(event):

    # Якщо журнал уже існує
    if os.path.exists(log_path):
        with open(log_path, "r", encoding="utf-8") as file:
            try:
                logs = json.load(file)

            except json.JSONDecodeError:
                logs = []

    else:
        logs = []

    # Додаємо нову подію
    logs.append(event)

    # Записуємо весь журнал назад
    with open(log_path, "w", encoding="utf-8") as file:
        json.dump(logs, file, indent=4, ensure_ascii=False)


# --------------------------------------------------
# АВТОРИЗАЦІЯ
# --------------------------------------------------


@log_event
def login(username: str, password: str) -> bool:

    if not username or not password:
        raise ValueError("Логін або пароль не можуть бути порожніми")

    # Хешуємо введений пароль
    entered_hash = generate_hash(password, salt)

    # Читаємо користувачів із CSV
    users_db = read_users()

    # Шукаємо потрібний логін
    for saved_username, saved_hash in users_db:
        if username == saved_username:
            # Порівнюємо хеші
            return entered_hash == saved_hash

    # Користувача немає
    return False


# --------------------------------------------------
# ГОЛОВНА ФУНКЦІЯ
# --------------------------------------------------


def main():

    try:
        print("Студент:", STUDENT_NAME)
        print("Група:", GROUP_NAME)
        print("Варіант:", VARIANT_NUMBER)
        print()

        # Створення бази користувачів
        create_users(users_to_register)

        # Читання бази назад із CSV
        loaded_users = read_users()

        print("База користувачів:")
        print("-" * 80)

        # Структурований вивід
        for username, hash_value in loaded_users:
            print(f"Username: {username} | Hash: {hash_value}")

        print("-" * 80)
        print()

        # Авторизація
        username = input("Введіть логін: ")

        password = input("Введіть пароль: ")

        if login(username, password):
            print("Авторизація успішна")

        else:
            print("Невірний логін або пароль")

    except FileNotFoundError as error:
        print("Файл не знайдено:", error)

    except PermissionError as error:
        print("Немає доступу до файлу:", error)

    except ValidationError as error:
        print("Помилка валідації:", error)

    except ValueError as error:
        print("Помилка значення:", error)

    except OSError as error:
        print("Помилка роботи з файлом:", error)


# --------------------------------------------------
# ЗАПУСК ПРОГРАМИ
# --------------------------------------------------

if __name__ == "__main__":
    main()
