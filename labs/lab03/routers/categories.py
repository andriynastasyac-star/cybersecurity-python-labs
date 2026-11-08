import sqlite3

from fastapi import APIRouter, HTTPException, Path, status

from labs.lab03.repository import (
    create_category,
    delete_category,
    get_categories,
)
from labs.lab03.schemas import CategoryCreate, CategoryRead

router = APIRouter(
    prefix="/categories",
    tags=["Категорії"],
)


@router.get(
    "",
    response_model=list[CategoryRead],
    summary="Отримати список категорій",
)
def list_categories():
    """Повернути всі категорії за зростанням id."""
    return get_categories()


@router.post(
    "",
    response_model=CategoryRead,
    status_code=status.HTTP_201_CREATED,
    summary="Створити категорію",
    responses={409: {"description": "Категорія вже існує"}},
)
def add_category(category: CategoryCreate):
    """Створити нову категорію."""
    try:
        category_id = create_category(category.name)
    except sqlite3.IntegrityError as error:
        raise HTTPException(
            status_code=409,
            detail="Категорія вже існує або порушено обмеження",
        ) from error

    return {
        "id": category_id,
        "name": category.name,
    }


@router.delete(
    "/{category_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Видалити порожню категорію",
    responses={
        404: {"description": "Категорію не знайдено"},
        409: {"description": "Категорія містить записи"},
    },
)
def remove_category(
    category_id: int = Path(gt=0),
):
    """Видалити категорію, якщо вона не містить записів."""
    try:
        deleted = delete_category(category_id)
    except sqlite3.IntegrityError as error:
        raise HTTPException(
            status_code=409,
            detail="Неможливо видалити категорію із записами",
        ) from error

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Категорію не знайдено",
        )
