from dataclasses import dataclass
from typing import Any

from app.application.use_cases import CreateCheckout, GetPaymentSummary, ListCredits
from app.application.webhook import ProcessWompiWebhook


@dataclass(frozen=True)
class ApplicationServices:
    list_credits: ListCredits
    get_payment_summary: GetPaymentSummary
    create_checkout: CreateCheckout
    process_wompi_webhook: ProcessWompiWebhook
    payment_repository: Any
