"""Чтение настроек окружения и проверка ключа подписи сессий."""

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT.parent / ".env")
SECRET = os.getenv("SESSION_SECRET", "")
if len(SECRET) < 32:
    raise RuntimeError("Set SESSION_SECRET in .env (at least 32 characters)")
URL = os.getenv("DATABASE_URL", "sqlite:///./designflow.db")
SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"
