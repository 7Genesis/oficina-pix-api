"""Simulador local do POST /pix do gateway, só para desenvolvimento.

Segue o formato da documentação do Juntos Se Faz e não exige token.
"""

import uuid
from datetime import UTC, datetime

from fastapi import FastAPI

app = FastAPI(title="Simulador de gateway (desenvolvimento)")


@app.post("/api/v1/pix", status_code=201)
def create_pix(body: dict) -> dict:
    charge_id = f"pix_{uuid.uuid4().hex[:16]}"
    return {
        **body,
        "id": charge_id,
        "type": "pix",
        "status": "pending",
        "environment": "local",
        "simulated": True,
        "created_at": datetime.now(UTC).isoformat(),
        "pix_code": f"SIMULATED_PIX_NOT_PAYABLE_{charge_id}",
    }
