"""Проверка учётных данных и хеширование паролей Argon2."""

from pwdlib import PasswordHash
from pydantic import BaseModel, Field, SecretStr

passwords = PasswordHash.recommended()


class Credentials(BaseModel):
    username: str = Field(min_length=3, max_length=40, pattern=r"^[\w.-]+$")
    password: SecretStr = Field(min_length=8, max_length=128)
