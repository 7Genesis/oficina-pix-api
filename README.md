# Oficina Pix API

API de cobrança Pix para ordens de serviço de uma oficina mecânica. O usuário cadastra uma ordem de serviço, gera a cobrança no gateway de testes e acompanha o estado do pagamento. É um projeto somente de back-end.

## Tecnologias

Python, FastAPI, SQLAlchemy, Alembic, PostgreSQL, httpx, PyJWT, bcrypt, pytest e Docker Compose.

## Arquitetura

| Pasta | Responsabilidade |
|---|---|
| `app/routers` | Rotas HTTP e documentação OpenAPI |
| `app/schemas` | Validação de entrada e formato das respostas |
| `app/services` | Regras de negócio |
| `app/repositories` | Consultas ao banco |
| `app/gateways` | Integração com o gateway de pagamento |
| `app/models` | Tabelas do banco |
| `app/core` | Configuração, segurança e erros |

## Variáveis de ambiente

```bash
cp .env.example .env
```

| Variável | Descrição |
|---|---|
| `POSTGRES_PASSWORD` | Senha do banco |
| `DATABASE_URL` | Conexão usada fora do Docker, com a mesma senha |
| `JWT_SECRET` | Assina os tokens de login (mínimo 32 caracteres) |
| `WEBHOOK_SECRET` | Assina os webhooks (mínimo 32 caracteres) |
| `GATEWAY_BASE_URL` | Endereço da API do gateway |
| `GATEWAY_TOKEN` | Token de staging do gateway |

Gere um valor diferente para cada senha e segredo:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(48))"
```

## Executar com Docker

Sobe o banco, aplica as migrações e inicia a API.

Com o gateway real, preencha `GATEWAY_TOKEN` e rode:

```bash
docker compose up -d --build
```

Sem token, use o simulador local. No `.env`, defina `GATEWAY_BASE_URL=http://simulator:9000/api/v1` e `GATEWAY_TOKEN=pendente`, e rode:

```bash
docker compose --profile simulador up -d --build
```

## Executar sem Docker

Requer Python 3.11 ou superior. O banco continua no Docker.

```bash
docker compose up -d db
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

Para usar o simulador fora do Docker, defina `GATEWAY_BASE_URL=http://localhost:9000/api/v1` e rode em outro terminal:

```bash
uvicorn scripts.gateway_simulator:app --port 9000
```

## Swagger UI

Endereço: <http://localhost:8000/docs>

1. Cadastre um usuário em `POST /auth/register`.
2. Faça login em `POST /auth/login` e copie o `access_token`.
3. Clique em **Authorize** e cole o token.
4. Crie uma ordem em `POST /service-orders`.
5. Gere a cobrança em `POST /service-orders/{order_id}/payments`.
6. Consulte em `GET /payments` ou `GET /payments/{payment_id}`.

## Endpoints

| Método e rota | Descrição |
|---|---|
| `GET /health` | Verifica se a API está no ar |
| `POST /auth/register` | Cadastra usuário |
| `POST /auth/login` | Gera o token de acesso |
| `GET /auth/me` | Dados do usuário autenticado |
| `POST /service-orders` | Cria ordem de serviço |
| `GET /service-orders/{order_id}` | Consulta ordem de serviço |
| `POST /service-orders/{order_id}/payments` | Gera cobrança Pix |
| `GET /payments` | Lista pagamentos, com filtros e paginação |
| `GET /payments/{payment_id}` | Consulta pagamento e histórico |
| `POST /webhooks/payments` | Recebe mudança de estado |

## Integração de pagamentos

Gateway escolhido: [Juntos Se Faz](https://www.juntosefaz.com.br/gateway/docs), ambiente de staging.

Fluxo:

1. A API grava o pagamento como `pending` antes de chamar o gateway.
2. Envia `POST /pix` com o valor da ordem e o id do pagamento como `reference`.
3. Guarda o id e o código Pix devolvidos.
4. Se o gateway falhar, o pagamento vira `failed` e a API responde `502` (ou `504` em caso de tempo esgotado). Uma nova tentativa é permitida.
5. O webhook leva o pagamento a `approved`, `declined` ou `failed`. Estado final não muda.

Uma ordem tem no máximo um pagamento pendente ou aprovado, garantido por índice no banco.

### Webhook

O gateway de staging é simulado e não envia webhooks. Por isso o webhook é disparado manualmente, assinado com HMAC-SHA256 no cabeçalho `X-Signature`. O `event_id` torna o reenvio inofensivo.

Gere a assinatura do corpo que será enviado, caractere por caractere igual:

```bash
docker compose exec api python -m scripts.sign_webhook '{"event_id":"evt-001","payment_id":"ID_DO_PAGAMENTO","status":"approved"}'
```

Sem Docker, use apenas `python -m scripts.sign_webhook '...'`. No Swagger, cole o mesmo corpo e a assinatura no campo `x-signature`.

### Limitações

- A integração **não foi validada contra o sandbox real**: o token de staging exige uma ativação paga. O cliente segue a documentação pública e foi testado com respostas simuladas.
- A documentação do gateway não oferece consulta de cobranças anteriores, então o estado é mantido no banco da API.
- Não há limite de requisições no login.

## Segurança

Senhas com bcrypt, token JWT com expiração, cada usuário acessa apenas os próprios dados, valor da cobrança vindo da ordem de serviço, webhook assinado e segredos fora do repositório.

## Testes

Com o banco no ar e o `.env` preenchido:

```bash
docker compose up -d db
python -m pytest
```

Os testes usam um banco separado, `oficina_test`, criado automaticamente. O gateway é simulado, sem acesso à internet.

## Uso de inteligência artificial

**Ferramenta:** Claude Code (Anthropic).

**Etapas:** pesquisa das APIs de pagamento, desenho da solução, geração de código, testes automatizados, revisão e documentação.

**Uso do código gerado:** a IA gerou o código como proposta, para eu avaliar o que entraria no projeto. Escolhi a stack, aprovei o desenho e digitei a maior parte do código. O webhook, o Docker, o simulador, este README e correções pequenas foram aplicados diretamente pela IA.

**Testes e validação:** os testes automatizados foram escritos e executados com a IA. Quando um teste falhava, o código era corrigido, sem ajustar o teste só para passar. Também houve revisão dos arquivos e execução do fluxo completo em Docker com o simulador local.

## API hospedada

Não há.
