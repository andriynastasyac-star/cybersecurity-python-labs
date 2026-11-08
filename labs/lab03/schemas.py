from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Name = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=2, max_length=40),
]

Code = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=3, max_length=40),
]

Title = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=3, max_length=120),
]

Score = Annotated[
    float,
    Field(ge=0, le=10, allow_inf_nan=False),
]

Status = Literal["new", "in_progress", "done"]


class CategoryCreate(BaseModel):
    """Дані для створення категорії."""

    model_config = ConfigDict(extra="forbid")

    name: Name


class CategoryRead(CategoryCreate):
    """Дані категорії у відповіді API."""

    id: int = Field(gt=0)


class RecordCreate(BaseModel):
    """Дані для створення запису."""

    model_config = ConfigDict(extra="forbid")

    code: Code
    title: Title
    category_id: int = Field(gt=0)
    value: Score
    status: Status


class RecordReplace(RecordCreate):
    """Дані для повної заміни полів запису через PUT."""


class RecordRead(RecordCreate):
    """Дані запису у відповіді API."""

    id: int = Field(gt=0)
    category_name: Name
