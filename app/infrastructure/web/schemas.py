from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class CreditResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    numero_credito: str = Field(examples=["CR-000123"])
    cuota_pendiente: Decimal = Field(examples=["385409"])
    saldo_total: Decimal = Field(examples=["2312454"])
    moneda: str = "COP"


class CreditListResponse(BaseModel):
    creditos: list[CreditResponse]


class PaymentSummaryResponse(BaseModel):
    numero_credito: str
    cuota_a_pagar: Decimal
    total_para_pagar_credito: Decimal
    moneda: str = "COP"


class CreatePaymentRequest(BaseModel):
    cedula: str = Field(pattern=r"^[0-9]{5,15}$", examples=["1000000001"])
    tipo_pago: Literal["CUOTA", "TOTAL"] = Field(
        description="CUOTA cobra total_pendiente_general; TOTAL cobra saldo_total_calculado."
    )


class CreatePaymentResponse(BaseModel):
    reference: str
    amount_in_cents: int
    currency: str
    checkout_url: str


class PaymentTransactionResponse(BaseModel):
    transaction_id: str
    status: str
    payment_method_type: str | None = None


class PaymentStatusResponse(BaseModel):
    reference: str
    numero_credito: str
    tipo_pago: str
    amount_in_cents: int
    currency: str
    status: str
    transactions: list[PaymentTransactionResponse]
