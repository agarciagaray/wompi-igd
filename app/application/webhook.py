from typing import Any

from app.domain.ports import PaymentRepository, WebhookVerifier


class ProcessWompiWebhook:
    def __init__(
        self,
        repository: PaymentRepository,
        verifier: WebhookVerifier,
        configured: bool,
    ) -> None:
        self._repository = repository
        self._verifier = verifier
        self._configured = configured

    def execute(
        self,
        payload: dict[str, Any],
        checksum_header: str | None,
    ) -> dict[str, Any]:
        if not self._configured:
            raise RuntimeError("WOMPI_EVENTS_SECRET no esta configurado")
        event = self._verifier.verify(payload, checksum_header)
        return self._repository.apply_webhook(event)
