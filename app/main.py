"""Запуск DesignFlow и локальная документация Swagger."""

from contextlib import asynccontextmanager
from pathlib import Path

import fastapi_offline
from fastapi import FastAPI
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from starlette.middleware.sessions import SessionMiddleware

from .config import ROOT, SECRET, SECURE
from .db import Base, engine
from .routers import api, pages, users
from .seed import initialize_demo


@asynccontextmanager
async def lifespan(app: FastAPI):
    
    """Подготовить таблицы и примеры до приёма запросов."""
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as db, db.begin():
            initialize_demo(db)
        yield
    finally:
        engine.dispose()


app = FastAPI(title="DesignFlow", lifespan=lifespan, docs_url=None, redoc_url=None)
app.add_middleware(
    SessionMiddleware, secret_key=SECRET, https_only=SECURE, same_site="lax"
)
app.mount("/static", StaticFiles(directory=ROOT / "static"))
app.mount(
    "/swagger", StaticFiles(directory=Path(fastapi_offline.__file__).parent / "static")
)


@app.get("/docs", include_in_schema=False)
def docs():
    """Дополнить стандартную страницу Swagger ссылкой возврата."""
    swagger = get_swagger_ui_html(
        openapi_url="/openapi.json",
        title="DesignFlow API",
        swagger_js_url="/swagger/swagger-ui-bundle.js",
        swagger_css_url="/swagger/swagger-ui.css",
        swagger_favicon_url="/static/images/logo.svg",
    )
    toolbar = """
    <nav class="docs-nav">
      <a id="docs-back" href="/">← Back</a>
      <strong>DesignFlow</strong>
    </nav>
    <script>
      const back = document.getElementById("docs-back");
      if (document.referrer) {
        const previous = new URL(document.referrer);
        const page = /^[/](?:(?:projects|tasks|clients)(?:[/](?:[0-9]+(?:[/]edit)?|form[/]new))?|analytics)?$/;
        if (previous.origin === location.origin && page.test(previous.pathname)) {
          back.href = previous.href;
        }
      }
    </script>
    """
    styles = """
    <style>
      @font-face {font-family:Manrope;src:url('/static/fonts/manrope.ttf')}
      .docs-nav {display:flex;align-items:center;gap:16px;padding:12px 4%;
                 background:#f3f5f2;font:600 16px Manrope,sans-serif}
      #docs-back {background:white;color:#212221;border:1px solid #e4e8e2;
                  padding:9px 16px;border-radius:32px;text-decoration:none}
      #docs-back:hover,#docs-back:focus-visible {background:#a4f5a8}
    </style>
    """
    html = swagger.body.decode("utf-8")
    return HTMLResponse(
        html.replace("</head>", styles + "</head>", 1).replace(
            "<body>", "<body>" + toolbar, 1
        )
    )


for module in (users, api, pages):
    app.include_router(module.router)
