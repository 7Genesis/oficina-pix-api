import pytest
from pydantic import ValidationError

from app.core.config import Settings


@pytest.mark.parametrize("field", ["jwt_secret", "webhook_secret"])
def test_short_secret_is_rejected(field: str) -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **{field: "curto"})


def test_secrets_are_masked() -> None:
    settings = Settings(_env_file=None)

    assert "token-de-teste" not in repr(settings)
