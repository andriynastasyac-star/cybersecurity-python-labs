import sqlite3
from typing import Annotated, Literal

from fastapi import APIRouter, Body, HTTPException, Path, Query, status

from labs.lab03.repository import (
    create_record,
    create_records_batch,
    delete_record,
    get_record,
    get_records,
    update_record,
)
from labs.lab03.schemas import RecordCreate, RecordRead, RecordReplace

router = APIRouter(
    prefix="/records",
    tags=["Записи"],
)


def handle_integrity_error(error: sqlite3.IntegrityError) -> None:
    """Перетворити помилку SQLite на HTTP-відповідь."""
    if "FOREIGN KEY constraint failed" in str(error):
        raise HTTPException(
            status_code=404,
            detail="Вказану категорію не знайдено",
        ) from error

    raise HTTPException(
        status_code=409,
        detail="Порушено обмеження унікальності або цілісності даних",
    ) from error


@router.get(
    "",
    response_model=list[RecordRead],
    summary="Отримати список записів",
)
def list_records(
    category_id: Annotated[int | None, Query(gt=0)] = None,
    status_filter: Annotated[
        Literal["new", "in_progress", "done"] | None,
        Query(alias="status"),
    ] = None,
    min_value: Annotated[
        float | None,
        Query(ge=0, le=10, allow_inf_nan=False),
    ] = None,
    q: Annotated[str | None, Query(min_length=1, max_length=120)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    """Повернути записи з фільтрацією та пагінацією."""
    return get_records(
        category_id=category_id,
        status=status_filter,
        min_value=min_value,
        q=q,
        limit=limit,
        offset=offset,
    )


@router.post(
    "",
    response_model=RecordRead,
    status_code=status.HTTP_201_CREATED,
    summary="Створити запис",
    responses={
        404: {"description": "Категорію не знайдено"},
        409: {"description": "Конфлікт даних"},
    },
)
def add_record(record: RecordCreate):
    """Додати новий запис до бази."""
    try:
        record_id = create_record(**record.model_dump())
    except sqlite3.IntegrityError as error:
        handle_integrity_error(error)

    return get_record(record_id)


@router.post(
    "/bulk",
    response_model=list[RecordRead],
    status_code=status.HTTP_201_CREATED,
    summary="Пакетне додавання записів",
    responses={
        404: {"description": "Категорію не знайдено"},
        409: {"description": "Конфлікт даних, пакет скасовано"},
    },
)
def add_records_bulk(
    records: Annotated[
        list[RecordCreate],
        Body(min_length=1, max_length=100),
    ],
):
    """Атомарно додати від 1 до 100 записів."""
    data = [record.model_dump() for record in records]

    try:
        created_ids = create_records_batch(data)
    except sqlite3.IntegrityError as error:
        handle_integrity_error(error)

    return [get_record(record_id) for record_id in created_ids]


@router.get(
    "/{record_id}",
    response_model=RecordRead,
    summary="Отримати запис за ID",
    responses={404: {"description": "Запис не знайдено"}},
)
def read_record(record_id: Annotated[int, Path(gt=0)]):
    """Знайти один запис."""
    record = get_record(record_id)

    if record is None:
        raise HTTPException(
            status_code=404,
            detail="Запис не знайдено",
        )

    return record


@router.put(
    "/{record_id}",
    response_model=RecordRead,
    summary="Повністю оновити запис",
    responses={
        404: {"description": "Запис або категорію не знайдено"},
        409: {"description": "Конфлікт даних"},
    },
)
def replace_record(
    record_id: Annotated[int, Path(gt=0)],
    record: RecordReplace,
):
    """Замінити всі змінювані поля запису."""
    try:
        updated = update_record(
            record_id,
            **record.model_dump(),
        )
    except sqlite3.IntegrityError as error:
        handle_integrity_error(error)

    if not updated:
        raise HTTPException(
            status_code=404,
            detail="Запис не знайдено",
        )

    return get_record(record_id)


@router.delete(
    "/{record_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Видалити запис",
    responses={404: {"description": "Запис не знайдено"}},
)
def remove_record(record_id: Annotated[int, Path(gt=0)]):
    """Видалити запис за ID."""
    deleted = delete_record(record_id)

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Запис не знайдено",
        )
