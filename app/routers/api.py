"""Общие маршруты для клиентов, проектов и задач."""

import secrets

from fastapi import APIRouter, Depends, Request

from ..crud import RESOURCES, owned, records, remove, save
from ..dependencies import DB, Account, header_check
from ..schemas import patch_schema

router = APIRouter(prefix="/api")
protected = [Depends(header_check)]


@router.get("/csrf")
def csrf(request: Request, user: Account):
    """Вернуть токен сессии для изменяющих запросов."""
    return {"token": request.session.setdefault("csrf", secrets.token_urlsafe())}


def resource(name, model, schema):
    """Зарегистрировать CRUD-маршруты одной модели с её схемами проверки."""
    routes = APIRouter(prefix="/" + name, tags=[name])
    patch = patch_schema(schema)

    @routes.get("")
    def listing(db: DB, user: Account):
        """Показать записи текущего пользователя."""
        return records(db, model, user.id)

    @routes.get("/{id}")
    def detail(id: int, db: DB, user: Account):
        """Получить одну запись по идентификатору."""
        return owned(db, model, user.id, id)

    @routes.post("", status_code=201, dependencies=protected)
    def create(data: schema, db: DB, user: Account):
        """Создать запись в личном кабинете."""
        return save(db, model, user.id, data.model_dump())

    @routes.patch("/{id}", dependencies=protected)
    def update(id: int, data: patch, db: DB, user: Account):
        """Обновить только поля, переданные в PATCH."""
        return save(db, model, user.id, data.model_dump(exclude_unset=True), id)

    @routes.delete("/{id}", status_code=204, dependencies=protected)
    def delete(id: int, db: DB, user: Account, confirm: bool = False):
        """Для удаления проекта вместе с задачами укажите confirm=true."""
        remove(db, model, user.id, id, confirm)

    router.include_router(routes)


for name, (model, schema) in RESOURCES.items():
    resource(name, model, schema)
