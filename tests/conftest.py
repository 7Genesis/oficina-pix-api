import os
from collections.abc import Iterator

import pytest
from dotenv import dotenv_values
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, make_url, text
from sqlalchemy.orm import Session

# Valores fictícios: os testes não dependem do .env local.
os.environ["DATABASE_URL"] = "postgresql+psycopg://teste:teste@localhost:5433/teste"
os.environ["JWT_SECRET"] = "j" * 32
os.environ["WEBHOOK_SECRET"] = "w" * 32
os.environ["GATEWAY_TOKEN"] = "token-de-teste"

import app.models  # noqa: E402,F401
from app.db import Base, get_db  # noqa: E402
from app.main import app as api  # noqa: E402


@pytest.fixture(scope="session")
def test_engine() -> Iterator[Engine]:
    """Banco separado (oficina_test) no mesmo PostgreSQL do .env."""
    url = make_url(
        os.environ.get("TEST_DATABASE_URL") or dotenv_values(".env")["DATABASE_URL"]
    )
    admin = create_engine(url, isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        exists = connection.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = 'oficina_test'")
        )
        if not exists:
            connection.execute(text("CREATE DATABASE oficina_test"))
    admin.dispose()

    engine = create_engine(url.set(database="oficina_test"))
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def db_session(test_engine: Engine) -> Iterator[Session]:
    """Tudo o que o teste grava é desfeito ao final."""
    with test_engine.connect() as connection:
        transaction = connection.begin()
        with Session(connection, join_transaction_mode="create_savepoint") as session:
            yield session
        transaction.rollback()


@pytest.fixture
def client(db_session: Session) -> Iterator[TestClient]:
    """API usando o banco de testes."""
    api.dependency_overrides[get_db] = lambda: db_session
    yield TestClient(api)
    api.dependency_overrides.clear()
