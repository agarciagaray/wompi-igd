from app.application.use_cases import CreateCheckout, GetPaymentSummary, ListCredits
from app.application.webhook import ProcessWompiWebhook
from app.domain.ports import CreditReadRepository, PaymentRepository
from app.infrastructure.adapters.wompi.checkout import WompiCheckoutGateway
from app.infrastructure.config.settings import Settings
from app.infrastructure.security.wompi_events import WompiEventsVerifier
from app.infrastructure.web.dependencies import ApplicationServices


def build_services(
    settings: Settings,
    credits: CreditReadRepository,
    payments: PaymentRepository,
) -> ApplicationServices:
    checkout_gateway = WompiCheckoutGateway(
        public_key=settings.wompi_public_key,
        integrity_secret=settings.wompi_integrity_secret.get_secret_value(),
        checkout_url=settings.wompi_checkout_url,
    )
    return ApplicationServices(
        list_credits=ListCredits(credits),
        get_payment_summary=GetPaymentSummary(credits),
        create_checkout=CreateCheckout(
            credits,
            payments,
            checkout_gateway,
            settings.app_base_url,
        ),
        process_wompi_webhook=ProcessWompiWebhook(
            payments,
            WompiEventsVerifier(settings.wompi_events_secret.get_secret_value()),
            settings.wompi_events_secret.get_secret_value().startswith("test_events_"),
        ),
        payment_repository=payments,
    )
