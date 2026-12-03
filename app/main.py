from fastapi import FastAPI

app = FastAPI(
    title="Oficina Pix API",
    version="1.0.0",
    description="Cobrança Pix para ordens de serviço de oficina mecânica.",
)


@app.get("/health", tags=["health"], summary="Verifica se a API está no ar")
def health() -> dict[str, str]:
    return {"status": "ok"}