from __future__ import annotations

import hashlib
import hmac
import re
from typing import Any

from app.domain.entities import TransactionUpdate, VerifiedWebhook
from app.domain.exceptions import InvalidWebhookSignature
from app.domain.ports import WebhookVerifier


def _property_value(data: dict[str, Any], property_path: str) -> str:
    current: Any = data
    for key in property_path.split("."):
        if not isinstance(current, dict) or key not in current:
            raise InvalidWebhookSignature
        current = current[key]
    if isinstance(current, bool) or not isinstance(current, (str, int, float)):
        raise InvalidWebhookSignature
    return str(current)


class WompiEventsVerifier(WebhookVerifier):
    def __init__(self, event_secret: str) -> None:
        self._event_secret = event_secret

    def verify(
        self,
        payload: dict[str, Any],
        checksum_header: str | None,
    ) -> VerifiedWebhook:
        return self._verify(payload, checksum_header)

    def _verify(
        self,
        payload: dict[str, Any],
        checksum_header: str | None,
    ) -> VerifiedWebhook:
        event_secret = self._event_secret
        signature = payload.get("signature")
        data = payload.get("data")
        timestamp = payload.get("timestamp")
        if (
            not isinstance(signature, dict)
            or not isinstance(data, dict)
            or isinstance(timestamp, bool)
            or not isinstance(timestamp, int)
            or not event_secret
        ):
            raise InvalidWebhookSignature

        properties = signature.get("properties")
        body_checksum = signature.get("checksum")
        if (
            not isinstance(properties, list)
            or not properties
            or any(not isinstance(item, str) or not item for item in properties)
        ):
            raise InvalidWebhookSignature

        header_checksum = checksum_header.strip() if checksum_header else None
        if body_checksum is not None and not isinstance(body_checksum, str):
            raise InvalidWebhookSignature
        if any(
            checksum and not re.fullmatch(r"[0-9a-fA-F]{64}", checksum)
            for checksum in (header_checksum, body_checksum)
        ):
            raise InvalidWebhookSignature
        if header_checksum and body_checksum and not hmac.compare_digest(
            header_checksum.lower(), body_checksum.lower()
        ):
            raise InvalidWebhookSignature
        expected_checksum = header_checksum or body_checksum
        if not isinstance(expected_checksum, str) or not re.fullmatch(
            r"[0-9a-fA-F]{64}", expected_checksum
        ):
            raise InvalidWebhookSignature

        signed_values = "".join(_property_value(data, path) for path in properties)
        message = f"{signed_values}{timestamp}{event_secret}"
        computed = hashlib.sha256(message.encode("utf-8")).hexdigest()
        if not hmac.compare_digest(computed, expected_checksum.lower()):
            raise InvalidWebhookSignature

        event_type = payload.get("event")
        if not isinstance(event_type, str) or payload.get("environment") != "test":
            raise InvalidWebhookSignature
        transaction = _parse_transaction(data) if event_type == "transaction.updated" else None
        return VerifiedWebhook(
            checksum=computed,
            event_type=event_type,
            timestamp=timestamp,
            payload=payload,
            transaction=transaction,
        )


def _parse_transaction(data: dict[str, Any]) -> TransactionUpdate | None:
    raw = data.get("transaction")
    if not isinstance(raw, dict):
        return None
    transaction_id = raw.get("id")
    reference = raw.get("reference")
    status = raw.get("status")
    amount = raw.get("amount_in_cents")
    currency = raw.get("currency")
    if (
        not isinstance(transaction_id, str)
        or not transaction_id
        or not isinstance(reference, str)
        or not reference
        or not isinstance(status, str)
        or not isinstance(amount, int)
        or isinstance(amount, bool)
        or not isinstance(currency, str)
    ):
        return None
    method = raw.get("payment_method_type")
    status_message = raw.get("status_message")
    return TransactionUpdate(
        transaction_id=transaction_id,
        reference=reference,
        status=status,
        amount_in_cents=amount,
        currency=currency,
        payment_method_type=method if isinstance(method, str) else None,
        status_message=status_message if isinstance(status_message, str) else None,
    )
