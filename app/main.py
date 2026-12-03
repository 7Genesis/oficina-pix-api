from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.errors import AppError
from app.routers import auth, payments, service_orders, webhooks

app = FastAPI(
    title="Oficina Pix API",
    version="1.0.0",
    description="Cobrança Pix para ordens de serviço de oficina mecânica.",
)
app.include_router(auth.router)
app.include_router(payments.router)
app.include_router(service_orders.router)
app.include_router(webhooks.router)


@app.exception_handler(AppError)
def handle_app_error(request: Request, error: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=error.status_code,
        content={"detail": error.detail},
        headers=error.headers,
    )


@app.get("/health", tags=["health"], summary="Verifica se a API está no ar")
def health() -> dict[str, str]:
    return {"status": "ok"}