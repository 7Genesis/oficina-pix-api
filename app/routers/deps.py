from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import UnauthorizedError
from app.core.security import decode_access_token
from app.db import get_db
from app.gateways.juntosefaz import JuntosSeFazGateway
from app.models import User
from app.repositories import users

bearer = HTTPBearer(auto_error=False)

DbSession = Annotated[Session, Depends(get_db)]


def get_current_user(
    session: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> User:
    if credentials is None:
        raise UnauthorizedError("Token não informado")
    user = users.get_by_id(session, decode_access_token(credentials.credentials))
    if user is None:
        raise UnauthorizedError("Token inválido ou expirado")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_gateway() -> JuntosSeFazGateway:
    settings = get_settings()
    return JuntosSeFazGateway(
        settings.gateway_base_url,
        settings.gateway_token.get_secret_value(),
        settings.gateway_timeout_seconds,
    )


Gateway = Annotated[JuntosSeFazGateway, Depends(get_gateway)]