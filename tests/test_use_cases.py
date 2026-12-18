from decimal import Decimal

import pytest

from app.application.use_cases import (
    CreateCheckout,
    GetPaymentSummary,
    ListCredits,
    amount_to_cents,
)
from app.domain.exceptions import CreditNotFound, InvalidCreditAmount
from tests.helpers import CEDULA, CREDIT_NUMBER, FakeCreditRepository, FakePaymentRepository


class FakeCheckoutGateway:
    def build_url(self, reference: str, amount_in_cents: int, redirect_url: str) -> str:
        return (
            f"https://checkout.wompi.co/p/?reference={reference}"
            f"&amount-in-cents={amount_in_cents}&redirect-url={redirect_url}"
        )


def test_list_credits_and_summary_use_igd_values() -> None:
    repository = FakeCreditRepository()

    assert len(ListCredits(repository).execute(CEDULA)) == 1
    summary = GetPaymentSummary(repository).execute(CEDULA, CREDIT_NUMBER)

    assert summary.cuota_a_pagar == Decimal("385409")
    assert summary.total_para_pagar_credito == Decimal("2312454")


def test_create_checkout_uses_server_amount_and_persists_unique_reference() -> None:
    payments = FakePaymentRepository()
    use_case = CreateCheckout(
        FakeCreditRepository(),
        payments,
        FakeCheckoutGateway(),
        "https://demo.example",
    )

    result = use_case.execute(CEDULA, CREDIT_NUMBER, "TOTAL")

    assert result.amount_in_cents == 231245400
    assert result.reference in payments.intents
    assert result.checkout_url.startswith("https://checkout.wompi.co/p/")
    assert payments.intents[result.reference].tipo_pago == "TOTAL"


def test_create_checkout_rejects_credit_not_owned_by_document() -> None:
    use_case = CreateCheckout(
        FakeCreditRepository(),
        FakePaymentRepository(),
        FakeCheckoutGateway(),
        "https://demo.example",
    )

    with pytest.raises(CreditNotFound):
        use_case.execute("1000000002", CREDIT_NUMBER, "CUOTA")


@pytest.mark.parametrize("value", [Decimal("0"), Decimal("-1"), Decimal("1.001"), Decimal("NaN")])
def test_amount_must_be_positive_and_representable_in_cents(value: Decimal) -> None:
    with pytest.raises(InvalidCreditAmount):
        amount_to_cents(value)
