from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core import security
from app.core.errors import ConflictError, UnauthorizedError
from app.models import User
from app.repositories import users

# Usado quando o e-mail não existe, para o login demorar o mesmo tempo.
DUMMY_HASH = security.hash_password("senha-inexistente")


def register(session: Session, email: str, password: str) -> User:
    if users.get_by_email(session, email):
        raise ConflictError("E-mail já cadastrado")
    user = User(email=email, password_hash=security.hash_password(password))
    users.add(session, user)
    try:
        session.commit()
    except IntegrityError as error:
        # Duas requisições simultâneas com o mesmo e-mail.
        session.rollback()
        raise ConflictError("E-mail já cadastrado") from error
    return user


def login(session: Session, email: str, password: str) -> str:
    user = users.get_by_email(session, email)
    password_hash = user.password_hash if user else DUMMY_HASH
    if not security.verify_password(password, password_hash) or not user:
        raise UnauthorizedError("E-mail ou senha inválidos")
    return security.create_access_token(user.id)