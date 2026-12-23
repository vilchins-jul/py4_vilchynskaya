"""Общие зависимости маршрутов и защита запросов."""

import secrets
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from .config import ROOT
from .db import database
from .models import User

DB = Annotated[Session, Depends(database)]
templates = Jinja2Templates(directory=ROOT / "templates")


def render(request: Request, page: str, code: int = 200, **context):
    """Передать в шаблон CSRF-токен текущей сессии."""
    token = request.session.setdefault("csrf", secrets.token_urlsafe())
    return templates.TemplateResponse(
        request=request,
        name=page + ".html",
        context=dict(csrf=token, **context),
        status_code=code,
    )


def current(request: Request, db: DB) -> User:
    """Определить пользователя или вернуть 401 для API и перенаправление для HTML."""
    uid = request.session.get("uid")
    user = db.get(User, uid) if uid else None
    if not user:
        if request.url.path.startswith("/api/"):
            raise HTTPException(401, "Sign in first")
        raise HTTPException(303, headers={"Location": "/login"})
    return user


Account = Annotated[User, Depends(current)]


def check(request: Request, token: str | None):
    """Сверить токен запроса с токеном в подписанной сессии."""
    if not token or not secrets.compare_digest(
        token.encode(), request.session.get("csrf", "").encode()
    ):
        raise HTTPException(403, "Invalid CSRF token")


def header_check(
    request: Request, user: Account, x_csrf_token: str | None = Header(None)
):
    """Проверить заголовок X-CSRF-Token после проверки входа."""
    check(request, x_csrf_token)
