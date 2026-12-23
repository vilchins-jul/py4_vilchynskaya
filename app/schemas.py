"""Проверка данных на входе в формы и API."""

from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, PositiveInt, create_model

Name = Annotated[str, Field(min_length=1, max_length=120)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ClientInput(Input):
    name: Name
    email: EmailStr | None = None
    company: Name | None = None


class WorkInput(Input):
    description: str = Field("", max_length=3000)
    deadline: date | None = None


class ProjectInput(WorkInput):
    name: Name
    client_id: PositiveInt | None = None
    status: Literal["planned", "active", "completed"] = "planned"


class TaskInput(WorkInput):
    title: Name
    project_id: PositiveInt | None = None
    status: Literal["todo", "in_progress", "done"] = "todo"
    priority: Literal["low", "medium", "high"] = "medium"


def patch_schema(schema):
    """Сделать поля необязательными для PATCH, сохранив ограничения их типов."""
    return create_model(
        schema.__name__ + "Patch",
        __base__=Input,
        **{
            key: (field.rebuild_annotation(), None)
            for key, field in schema.model_fields.items()
        },
    )
