"""Assina um corpo de webhook para testar pelo Swagger ou cURL.

Uso: python -m scripts.sign_webhook '{"event_id": "evt-001", ...}'
"""

import sys

from app.core.security import sign_webhook

if __name__ == "__main__":
    print(sign_webhook(sys.argv[1].encode()))
