import hashlib
import hmac
from typing import Any

import httpx
from fastapi import HTTPException, status

from app.config import get_settings

RAZORPAY_ORDERS_URL = "https://api.razorpay.com/v1/orders"


def create_order(amount_paise: int, receipt: str, currency: str = "INR") -> dict[str, Any]:
    s = get_settings()
    if not (s.razorpay_key_id and s.razorpay_key_secret):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Razorpay is not configured on the server",
        )
    try:
        resp = httpx.post(
            RAZORPAY_ORDERS_URL,
            auth=(s.razorpay_key_id, s.razorpay_key_secret),
            json={"amount": amount_paise, "currency": currency, "receipt": receipt[:40]},
            timeout=15,
        )
    except httpx.HTTPError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail="Could not reach Razorpay"
        ) from None
    if resp.status_code >= 400:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail="Razorpay rejected the order request"
        )
    data: dict[str, Any] = resp.json()
    return data


def verify_signature(order_id: str, payment_id: str, signature: str) -> bool:
    """Razorpay signature = HMAC_SHA256(order_id + '|' + payment_id, key_secret)."""
    secret = get_settings().razorpay_key_secret
    if not secret:
        return False
    expected = hmac.new(
        secret.encode("utf-8"), f"{order_id}|{payment_id}".encode(), hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature)
