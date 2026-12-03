import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class Credentials(BaseModel):
    email: EmailStr = Field(examples=["mecanico@example.com"])
    password: str = Field(max_length=72, examples=["senha-de-exemplo"])

    @field_validator("email")
    @classmethod
    def lowercase_email(cls, value: str) -> str:
        return value.lower()

    @field_validator("password")
    @classmethod
    def limit_password_bytes(cls, value: str) -> str:
        # O bcrypt aceita no máximo 72 bytes, e acentos ocupam 2.
        if len(value.encode()) > 72:
            raise ValueError("A senha deve ter no máximo 72 bytes")
        return value


class RegisterRequest(Credentials):
    password: str = Field(
        min_length=8, max_length=72, examples=["senha-de-exemplo"]
    )


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"