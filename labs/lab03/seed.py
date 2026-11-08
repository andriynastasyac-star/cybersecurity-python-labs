
import json
import sqlite3
from pathlib import Path

from labs.lab03.database import get_connection, initialize_database


SEED_PATH = Path(__file__).resolve().parent / "data" / "seed.json"


def load_seed_data() -> dict:
    """Зчитати початкові дані з JSON."""
    with SEED_PATH.open(encoding="utf-8") as file:
        return json.load(file)


def seed_database() -> None:
    """Заповнити базу початковими даними в одній транзакції."""
    initialize_database()
    data = load_seed_data()

    categories = data["categories"]
    records = data["records"]

    if len(categories) != 3 or len(records) != 8:
        raise ValueError("Потрібно рівно 3 категорії та 8 записів")

    connection = get_connection()

    try:
        connection.execute("BEGIN TRANSACTION")

        existing = connection.execute(
            "SELECT COUNT(*) FROM categories"
        ).fetchone()[0]

        existing_records = connection.execute(
            "SELECT COUNT(*) FROM records"
        ).fetchone()[0]

        if existing or existing_records:
            connection.rollback()
            print("База вже містить дані. Повторне заповнення пропущено.")
            return

        connection.executemany(
            "INSERT INTO categories (id, name) VALUES (?, ?)",
            [
                (category["id"], category["name"])
                for category in categories
            ],
        )

        connection.executemany(
            """
            INSERT INTO records
                (code, title, category_id, value, status)
            VALUES (?, ?, ?, ?, ?)
            """,
            [
                (
                    record["code"],
                    record["title"],
                    record["category_id"],
                    record["value"],
                    record["status"],
                )
                for record in records
            ],
        )

        connection.commit()
        print("Початкові дані успішно додано: 3 категорії та 8 записів.")

    except (sqlite3.Error, KeyError, TypeError, ValueError):
        connection.rollback()
        raise
    finally:
        connection.close()


if __name__ == "__main__":
    seed_database()
