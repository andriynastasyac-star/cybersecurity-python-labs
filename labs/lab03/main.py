from contextlib import asynccontextmanager

from fastapi import FastAPI

from labs.lab03.config import APP_DESCRIPTION, APP_TITLE, UNIT
from labs.lab03.database import initialize_database
from labs.lab03.routers import categories, records
from shared.student import GROUP_NAME, STUDENT_NAME, VARIANT_NUMBER


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Ініціалізувати базу даних під час запуску API."""
    initialize_database()
    yield


app = FastAPI(
    title=APP_TITLE,
    description=f"{APP_DESCRIPTION}\n\nОдиниця вимірювання: {UNIT}",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/ping", tags=["Службові"], summary="Перевірити доступність API")
def ping():
    """Повернути статус роботи API."""      #перевірка доступності API
    return {"status": "ok"}


@app.get("/student", tags=["Службові"], summary="Отримати дані студента")
def student():
    """Повернути дані з модуля shared.student."""
    return {
        "student_name": STUDENT_NAME,
        "group_name": GROUP_NAME,
        "variant_number": VARIANT_NUMBER,
    }


app.include_router(categories.router)
app.include_router(records.router)
