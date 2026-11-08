import sqlite3
from contextlib import closing

from labs.lab03.database import get_connection


def create_category(name: str) -> int:
    """Створити категорію та повернути її id."""
    with closing(get_connection()) as connection, connection:
        cursor = connection.execute(
            "INSERT INTO categories (name) VALUES (?)",
            (name,),
        )
        return cursor.lastrowid


def get_categories() -> list[dict]:
    """Отримати всі категорії."""
    with closing(get_connection()) as connection:
        connection.row_factory = sqlite3.Row

        rows = connection.execute(
            "SELECT id, name FROM categories ORDER BY id"
        ).fetchall()

        return [dict(row) for row in rows]


def delete_category(category_id: int) -> bool:
    """Видалити категорію, якщо вона не містить записів."""
    with closing(get_connection()) as connection, connection:
        cursor = connection.execute(
            "DELETE FROM categories WHERE id = ?",
            (category_id,),
        )
        return cursor.rowcount > 0


def create_record(
    code: str,
    title: str,
    category_id: int,
    value: float,
    status: str,
) -> int:
    """Створити запис та повернути його id."""
    with closing(get_connection()) as connection, connection:
        cursor = connection.execute(
            """
                INSERT INTO records
                    (code, title, category_id, value, status)
                VALUES (?, ?, ?, ?, ?)
                """,
            (code, title, category_id, value, status),
        )
        return cursor.lastrowid


def get_record(record_id: int) -> dict | None:
    """Отримати запис разом із назвою категорії."""
    with closing(get_connection()) as connection:
        connection.row_factory = sqlite3.Row

        row = connection.execute(
            """
            SELECT
                records.id,
                records.code,
                records.title,
                records.category_id,
                categories.name AS category_name,
                records.value,
                records.status
            FROM records
            JOIN categories
                ON records.category_id = categories.id
            WHERE records.id = ?
            """,
            (record_id,),
        ).fetchone()

        return dict(row) if row else None


def get_records(
    category_id: int | None = None,
    status: str | None = None,
    min_value: float | None = None,
    q: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> list[dict]:
    """Отримати записи з фільтрами та пагінацією."""
    if limit < 1 or limit > 100 or offset < 0:
        raise ValueError("Некоректні параметри пагінації")

    if min_value is not None and not 0 <= min_value <= 10:
        raise ValueError("Оцінка повинна бути від 0 до 10")

    if q is not None and not 1 <= len(q) <= 120:
        raise ValueError("Довжина пошуку повинна бути від 1 до 120")

    query = """
        SELECT
            records.id,
            records.code,
            records.title,
            records.category_id,
            categories.name AS category_name,
            records.value,
            records.status
        FROM records
        JOIN categories
            ON records.category_id = categories.id
        WHERE 1 = 1
    """

    parameters = []

    if category_id is not None:
        query += " AND records.category_id = ?"
        parameters.append(category_id)

    if status is not None:
        query += " AND records.status = ?"
        parameters.append(status)

    if min_value is not None:
        query += " AND records.value >= ?"
        parameters.append(min_value)

    if q is not None:
        query += " AND instr(records.title, ?) > 0"
        parameters.append(q)

    query += " ORDER BY records.id ASC LIMIT ? OFFSET ?"
    parameters.extend([limit, offset])

    with closing(get_connection()) as connection:
        connection.row_factory = sqlite3.Row

        rows = connection.execute(query, parameters).fetchall()

        return [dict(row) for row in rows]


def update_record(
    record_id: int,
    code: str,
    title: str,
    category_id: int,
    value: float,
    status: str,
) -> bool:
    """Оновити змінювані поля запису."""
    with closing(get_connection()) as connection, connection:
        cursor = connection.execute(
            """
                UPDATE records
                SET code = ?,
                    title = ?,
                    category_id = ?,
                    value = ?,
                    status = ?
                WHERE id = ?
                """,
            (
                code,
                title,
                category_id,
                value,
                status,
                record_id,
            ),
        )
        return cursor.rowcount > 0


def delete_record(record_id: int) -> bool:
    """Видалити запис за id."""
    with closing(get_connection()) as connection, connection:
        cursor = connection.execute(
            "DELETE FROM records WHERE id = ?",
            (record_id,),
        )
        return cursor.rowcount > 0


def create_records_batch(records: list[dict]) -> list[int]:
    """Додати пакет записів в одній транзакції."""
    created_ids = []

    with closing(get_connection()) as connection, connection:
        for record in records:
            cursor = connection.execute(
                """
                    INSERT INTO records
                        (code, title, category_id, value, status)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                (
                    record["code"],
                    record["title"],
                    record["category_id"],
                    record["value"],
                    record["status"],
                ),
            )

            created_ids.append(cursor.lastrowid)

    return created_ids
