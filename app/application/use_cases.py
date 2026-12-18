from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from uuid import uuid4

from app.domain.entities import Credit, PaymentIntent
from app.domain.exceptions import CreditNotFound, InvalidCreditAmount
from app.domain.ports import CheckoutGateway, CreditReadRepository, PaymentRepository


@dataclass(frozen=True)
class PaymentSummary:
    numero_credito: str
    cuota_a_pagar: Decimal
    total_para_pagar_credito: Decimal
    moneda: str = "COP"


@dataclass(frozen=True)
class CheckoutDetails:
    reference: str
    amount_in_cents: int
    currency: str
    checkout_url: str


def amount_to_cents(amount: Decimal) -> int:
    if not amount.is_finite() or amount <= 0:
        raise InvalidCreditAmount
    cents = amount * 100
    if cents != cents.to_integral_value():
        raise InvalidCreditAmount
    return int(cents)


class ListCredits:
    def __init__(self, repository: CreditReadRepository) -> None:
        self._repository = repository

    def execute(self, cedula: str) -> list[Credit]:
        return self._repository.list_by_cedula(cedula)


class GetPaymentSummary:
    def __init__(self, repository: CreditReadRepository) -> None:
        self._repository = repository

    def execute(self, cedula: str, numero_credito: str) -> PaymentSummary:
        credit = self._find_credit(cedula, numero_credito)
        amount_to_cents(credit.cuota_pendiente)
        amount_to_cents(credit.saldo_total)
        return PaymentSummary(
            numero_credito=credit.numero_credito,
            cuota_a_pagar=credit.cuota_pendiente,
            total_para_pagar_credito=credit.saldo_total,
        )

    def _find_credit(self, cedula: str, numero_credito: str) -> Credit:
        credit = self._repository.get_by_cedula_and_number(cedula, numero_credito)
        if credit is None:
            raise CreditNotFound
        return credit


class CreateCheckout:
    def __init__(
        self,
        credits: CreditReadRepository,
        payments: PaymentRepository,
        checkout_gateway: CheckoutGateway,
        app_base_url: str,
    ) -> None:
        self._credits = credits
        self._payments = payments
        self._checkout_gateway = checkout_gateway
        self._app_base_url = app_base_url.rstrip("/")

    def execute(self, cedula: str, numero_credito: str, tipo_pago: str) -> CheckoutDetails:
        if tipo_pago not in {"CUOTA", "TOTAL"}:
            raise ValueError("tipo_pago debe ser CUOTA o TOTAL")
        credit = self._credits.get_by_cedula_and_number(cedula, numero_credito)
        if credit is None:
            raise CreditNotFound
        amount = credit.cuota_pendiente if tipo_pago == "CUOTA" else credit.saldo_total
        amount_in_cents = amount_to_cents(amount)
        reference = f"IGD-{uuid4().hex}"
        intent = PaymentIntent(
            reference=reference,
            cedula=credit.cedula,
            numero_credito=credit.numero_credito,
            tipo_pago=tipo_pago,
            amount_in_cents=amount_in_cents,
        )
        checkout_url = self._checkout_gateway.build_url(
            reference,
            amount_in_cents,
            f"{self._app_base_url}/resultado?reference={reference}",
        )
        self._payments.create_intent(intent)
        return CheckoutDetails(reference, amount_in_cents, "COP", checkout_url)
