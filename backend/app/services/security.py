"""
Lightweight HMAC-signed tokens for the "Yes Completed" / "Still Working"
email links, so anyone with the link can update exactly one task's status
without needing to log in — but can't forge tokens for other tasks.
"""
import hashlib
import hmac
import time
from typing import Optional, Tuple

from app.config import settings

TOKEN_TTL_SECONDS = 60 * 60 * 24 * 30  # links stay valid for 30 days


def _sign(payload: str) -> str:
    return hmac.new(
        settings.confirm_token_secret.encode(),
        payload.encode(),
        hashlib.sha256,
    ).hexdigest()


def make_confirm_token(task_id: str, decision: str) -> str:
    """decision is 'yes' or 'no'. Token format: task_id.decision.expiry.signature"""
    expiry = int(time.time()) + TOKEN_TTL_SECONDS
    payload = f"{task_id}.{decision}.{expiry}"
    signature = _sign(payload)
    return f"{payload}.{signature}"


def verify_confirm_token(token: str) -> Optional[Tuple[str, str]]:
    """Returns (task_id, decision) if valid and not expired, else None."""
    try:
        task_id, decision, expiry_str, signature = token.split(".")
    except ValueError:
        return None

    payload = f"{task_id}.{decision}.{expiry_str}"
    expected_signature = _sign(payload)
    if not hmac.compare_digest(expected_signature, signature):
        return None

    if int(expiry_str) < time.time():
        return None

    if decision not in ("yes", "no"):
        return None

    return task_id, decision
