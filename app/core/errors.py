class AppError(Exception):
    """Erro de negócio convertido em resposta HTTP."""

    status_code = 400
    headers: dict[str, str] | None = None

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


class UnauthorizedError(AppError):
    status_code = 401
    headers = {"WWW-Authenticate": "Bearer"}


class ConflictError(AppError):
    status_code = 409
    

class NotFoundError(AppError):
    status_code = 404


class GatewayError(AppError):
    status_code = 502


class GatewayTimeoutError(GatewayError):
    status_code = 504
