from dataclasses import dataclass
from decimal import Decimal
from typing import Any


@dataclass(frozen=True)
class Credit:
    cedula: str
    numero_credito: str
    cuota_pendiente: Decimal
    saldo_total: Decimal

    @classmethod
    def from_record(cls, record: dict[str, Any]) -> "Credit":
        try:
            return cls(
                cedula=str(record["cedula"]).strip(),
                numero_credito=str(record["numero_credito"]).strip(),
                cuota_pendiente=Decimal(str(record["total_pendiente_general"])),
                saldo_total=Decimal(str(record["saldo_total_calculado"])),
            )
        except (KeyError, ValueError, TypeError) as exc:
            raise ValueError("La vista de cartera devolvio datos invalidos") from exc


@dataclass(frozen=True)
class PaymentIntent:
    reference: str
    cedula: str
    numero_credito: str
    tipo_pago: str
    amount_in_cents: int
    currency: str = "COP"


@dataclass(frozen=True)
class TransactionUpdate:
    transaction_id: str
    reference: str
    status: str
    amount_in_cents: int
    currency: str
    payment_method_type: str | None = None
    status_message: str | None = None


@dataclass(frozen=True)
class VerifiedWebhook:
    checksum: str
    event_type: str
    timestamp: int
    payload: dict[str, Any]
    transaction: TransactionUpdate | None
