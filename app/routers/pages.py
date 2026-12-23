"""HTML-страницы личного кабинета."""

from collections import Counter
from datetime import date
from typing import Literal

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse
from pydantic import ValidationError

from ..crud import RESOURCES, owned, records, remove, save
from ..dependencies import DB, Account, check, render
from ..models import Project

router = APIRouter(include_in_schema=False)
Kind = Literal["tasks", "clients", "projects"]
statuses = ("todo", "in_progress", "done")


def workspace(db, user):
    """Собрать записи владельца и статистику для шаблонов."""
    data = {name: records(db, model, user.id) for name, (model, _) in RESOURCES.items()}
    today = date.today()
    tasks = data["tasks"]
    counts = Counter(t.status for t in tasks)
    pending = sorted(
        (t for t in tasks if t.deadline and t.status != "done"),
        key=lambda t: t.deadline,
    )

    def progress(items):
        """Рассчитать процент выполненных задач без хранения в базе."""
        if not items:
            return 0
        completed = sum(task.status == "done" for task in items)
        return round(100 * completed / len(items))

    return dict(
        **data,
        counts=counts,
        progress=progress,
        statuses=statuses,
        today=today,
        late=[t for t in pending if t.deadline < today],
        upcoming=[t for t in pending if t.deadline >= today][:5],
        project_names={p.id: p.name for p in data["projects"]},
        client_names={c.id: c.name for c in data["clients"]},
    )


@router.get("/")
@router.get("/analytics")
@router.get("/clients")
@router.get("/projects")
@router.get("/tasks")
def index(
    request: Request,
    db: DB,
    user: Account,
    q: str = "",
    status: str = "",
    priority: str = "",
    project_id: str = "",
):
    """Отфильтровать данные для выбранного раздела."""
    page = request.url.path.strip("/") or "dashboard"
    data = workspace(db, user)
    if page == "tasks":
        data["tasks"] = [
            t
            for t in data["tasks"]
            if q.casefold() in t.title.casefold()
            and (not status or status == t.status)
            and (not priority or priority == t.priority)
            and (not project_id or str(t.project_id) == project_id)
        ]
    if page == "projects":
        data["projects"] = [
            p for p in data["projects"] if q.casefold() in p.name.casefold()
        ]
    return render(request, page, page_name=page, user=user, **data)


@router.get("/projects/{id}")
def detail(id: int, request: Request, db: DB, user: Account):
    """Показать проект после проверки прав доступа."""
    project = owned(db, Project, user.id, id)
    return render(
        request,
        "project_detail",
        user=user,
        page_name="projects",
        project=project,
        **workspace(db, user),
    )


def editor(request, db, user, kind, values, key=None, error=None):
    """Заполнить форму значениями записи или данными неудачной отправки."""
    return render(
        request,
        "editor",
        422 if error else 200,
        user=user,
        page_name=kind,
        values=values,
        key=key,
        error=error,
        **workspace(db, user),
    )


@router.get("/{kind}/form/new")
def new(
    kind: Kind, request: Request, db: DB, user: Account, project_id: int | None = None
):
    """Открыть форму создания с начальными значениями."""
    return editor(
        request, db, user, kind, {"project_id": project_id, "priority": "medium"}
    )


@router.get("/{kind}/{id}/edit")
def edit(kind: Kind, id: int, request: Request, db: DB, user: Account):
    """Загрузить запись текущего пользователя для редактирования."""
    row = owned(db, RESOURCES[kind][0], user.id, id)
    return editor(request, db, user, kind, row, id)


@router.post("/{kind}/save")
async def submit(
    kind: Kind, request: Request, db: DB, user: Account, id: int | None = None
):
    """Проверить форму и после сохранения перенаправить на список."""
    values = dict(await request.form())
    check(request, values.pop("csrf", None))
    model, schema = RESOURCES[kind]
    for field in ("project_id", "client_id", "deadline", "company", "email"):
        if values.get(field) == "":
            values[field] = None
    try:
        validated = schema.model_validate(values)
        save(db, model, user.id, validated.model_dump(), id)
    except ValidationError as exc:
        issue = exc.errors()[0]
        return editor(
            request, db, user, kind, values, id, f"{issue['loc'][0]} — {issue['msg']}"
        )
    return RedirectResponse("/" + kind, 303)


@router.post("/{kind}/{id}/delete")
async def delete(kind: Kind, id: int, request: Request, db: DB, user: Account):
    """Проверить подтверждение удаления и вернуться к списку."""
    form = await request.form()
    check(request, form.get("csrf"))
    remove(db, RESOURCES[kind][0], user.id, id, form.get("confirm") == "yes")
    return RedirectResponse("/" + kind, 303)
