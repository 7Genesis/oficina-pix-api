from fastapi import APIRouter, status

from app.routers.deps import CurrentUser, DbSession
from app.schemas.auth import (
    Credentials,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.schemas.error import ErrorResponse
from app.services import auth

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Cadastra um usuário",
    responses={409: {"model": ErrorResponse, "description": "E-mail já cadastrado"}},
)
def register(data: RegisterRequest, session: DbSession):
    return auth.register(session, data.email, data.password)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Gera um token de acesso",
    responses={401: {"model": ErrorResponse, "description": "Credenciais inválidas"}},
)
def login(data: Credentials, session: DbSession):
    return TokenResponse(access_token=auth.login(session, data.email, data.password))


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Dados do usuário autenticado",
    responses={401: {"model": ErrorResponse, "description": "Não autenticado"}},
)
def me(user: CurrentUser):
    return user