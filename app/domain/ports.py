from typing import Any, Protocol

from app.domain.entities import Credit, PaymentIntent, VerifiedWebhook


class CreditReadRepository(Protocol):
    def list_by_cedula(self, cedula: str) -> list[Credit]: ...

    def get_by_cedula_and_number(self, cedula: str, numero_credito: str) -> Credit | None: ...


class PaymentRepository(Protocol):
    def create_intent(self, intent: PaymentIntent) -> None: ...

    def get_payment_status(self, reference: str) -> dict[str, Any] | None: ...

    def apply_webhook(self, event: VerifiedWebhook) -> dict[str, Any]: ...


class CheckoutGateway(Protocol):
    def build_url(
        self,
        reference: str,
        amount_in_cents: int,
        redirect_url: str,
    ) -> str: ...


class WebhookVerifier(Protocol):
    def verify(
        self,
        payload: dict[str, Any],
        checksum_header: str | None,
    ) -> VerifiedWebhook: ...
