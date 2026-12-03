import os

# Valores fictícios: os testes não dependem do .env local.
os.environ["DATABASE_URL"] = "postgresql+psycopg://teste:teste@localhost:5433/teste"
os.environ["JWT_SECRET"] = "j" * 32
os.environ["WEBHOOK_SECRET"] = "w" * 32
os.environ["GATEWAY_TOKEN"] = "token-de-teste"
