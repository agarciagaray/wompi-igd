from __future__ import annotations

import hashlib
from decimal import Decimal
from typing import Any

from app.domain.entities import Credit, PaymentIntent, VerifiedWebhook

EVENTS_SECRET = "test_events_example"
CEDULA = "1000000001"
CREDIT_NUMBER = "CR-000123"


def sample_credit() -> Credit:
    return Credit(
        cedula=CEDULA,
        numero_credito=CREDIT_NUMBER,
        cuota_pendiente=Decimal("385409"),
        saldo_total=Decimal("2312454"),
    )


def signed_event(
    reference: str,
    status: str = "APPROVED",
    amount: int = 38540900,
    currency: str = "COP",
    transaction_id: str = "tx-test-1",
    event_type: str = "transaction.updated",
    secret: str = EVENTS_SECRET,
) -> dict[str, Any]:
    timestamp = 1796000000
    data = {
        "transaction": {
            "id": transaction_id,
            "reference": reference,
            "status": status,
            "amount_in_cents": amount,
            "currency": currency,
            "payment_method_type": "CARD",
        }
    }
    properties = ["transaction.id", "transaction.status", "transaction.amount_in_cents"]
    values = f"{transaction_id}{status}{amount}"
    checksum = hashlib.sha256(f"{values}{timestamp}{secret}".encode()).hexdigest()
    return {
        "event": event_type,
        "data": data,
        "environment": "test",
        "signature": {"properties": properties, "checksum": checksum},
        "timestamp": timestamp,
        "sent_at": "2026-12-16T17:00:00.000Z",
    }


def verified_event(reference: str, **kwargs: Any) -> VerifiedWebhook:
    from app.infrastructure.security.wompi_events import WompiEventsVerifier

    return WompiEventsVerifier(EVENTS_SECRET).verify(signed_event(reference, **kwargs), None)


class FakeCreditRepository:
    def list_by_cedula(self, cedula: str) -> list[Credit]:
        return [sample_credit()] if cedula == CEDULA else []

    def get_by_cedula_and_number(self, cedula: str, numero_credito: str) -> Credit | None:
        if cedula == CEDULA and numero_credito == CREDIT_NUMBER:
            return sample_credit()
        return None


class FakePaymentRepository:
    def __init__(self) -> None:
        self.intents: dict[str, PaymentIntent] = {}
        self.events: set[str] = set()
        self.statuses: dict[str, str] = {}
        self.transactions: dict[str, list[dict[str, Any]]] = {}

    def create_intent(self, intent: PaymentIntent) -> None:
        self.intents[intent.reference] = intent
        self.statuses[intent.reference] = "CREATED"
        self.transactions[intent.reference] = []

    def get_payment_status(self, reference: str) -> dict[str, Any] | None:
        intent = self.intents.get(reference)
        if intent is None:
            return None
        return {
            "reference": reference,
            "numero_credito": intent.numero_credito,
            "tipo_pago": intent.tipo_pago,
            "amount_in_cents": intent.amount_in_cents,
            "currency": intent.currency,
            "status": self.statuses[reference],
            "transactions": self.transactions[reference],
        }

    def apply_webhook(self, event: VerifiedWebhook) -> dict[str, Any]:
        if event.checksum in self.events:
            return {"duplicate": True, "applied": False}
        self.events.add(event.checksum)
        transaction = event.transaction
        intent = self.intents.get(transaction.reference) if transaction else None
        if (
            event.event_type != "transaction.updated"
            or not transaction
            or not intent
            or transaction.amount_in_cents != intent.amount_in_cents
            or transaction.currency != intent.currency
        ):
            return {"duplicate": False, "applied": False}
        self.statuses[intent.reference] = transaction.status
        self.transactions[intent.reference].append(
            {
                "transaction_id": transaction.transaction_id,
                "status": transaction.status,
                "payment_method_type": transaction.payment_method_type,
            }
        )
        return {"duplicate": False, "applied": True}
