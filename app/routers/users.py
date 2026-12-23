"""Регистрация и управление сессией."""

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from ..auth import Credentials, passwords
from ..dependencies import DB, Account, check, render
from ..models import User
from ..seed import seed

router = APIRouter(include_in_schema=False)


@router.get("/login")
@router.get("/register")
def form(request: Request):
    """Показать форму входа или регистрации."""
    return render(request, "account", register=request.url.path == "/register")


@router.post("/login")
@router.post("/register")
async def submit(request: Request, db: DB):
    """Проверить данные и начать новую сессию после регистрации или входа."""
    data = await request.form()
    check(request, data.get("csrf"))
    register = request.url.path == "/register"
    name = data.get("username", "").strip()

    def error(reason):
        """Вернуть форму с именем пользователя без введённого пароля."""
        return render(
            request, "account", 422, register=register, username=name, error=reason
        )

    try:
        credentials = Credentials(username=name, password=data.get("password", ""))
    except ValidationError:
        return error("format")
    password = credentials.password.get_secret_value()
    if register:
        user = User(username=name, password_hash=passwords.hash(password))
        try:
            db.add(user)
            db.flush()
            seed(db, user.id)
            db.commit()
        except IntegrityError:
            db.rollback()
            return error("taken")
    else:
        user = db.scalar(select(User).filter_by(username=name))
        if not user or not passwords.verify(password, user.password_hash):
            return error("invalid")
    request.session.clear()
    request.session["uid"] = user.id
    return RedirectResponse("/", 303)


@router.post("/logout")
async def logout(request: Request, user: Account):
    """Завершить сессию после проверки CSRF-токена."""
    check(request, (await request.form()).get("csrf"))
    request.session.clear()
    return RedirectResponse("/login", 303)
