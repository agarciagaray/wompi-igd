import asyncio

import httpx
from app.application.use_cases import CreateCheckout, GetPaymentSummary, ListCredits
from app.application.webhook import ProcessWompiWebhook
from app.infrastructure.config.settings import Settings
from app.infrastructure.security.wompi_events import WompiEventsVerifier
from app.infrastructure.web.dependencies import ApplicationServices
from app.main import create_app
from tests.helpers import (
    CEDULA,
    CREDIT_NUMBER,
    EVENTS_SECRET,
    FakeCreditRepository,
    FakePaymentRepository,
    signed_event,
)


class FakeCheckoutGateway:
    def build_url(self, reference: str, amount_in_cents: int, redirect_url: str) -> str:
        return (
            f"https://checkout.wompi.co/p/?reference={reference}"
            f"&amount-in-cents={amount_in_cents}"
        )


def build_client():
    credits = FakeCreditRepository()
    payments = FakePaymentRepository()
    settings = Settings(
        _env_file=None,
        app_base_url="http://testserver",
        wompi_public_key="pub_test_fake",
        wompi_integrity_secret="test_integrity_fake",
        wompi_events_secret=EVENTS_SECRET,
    )
    services = ApplicationServices(
        list_credits=ListCredits(credits),
        get_payment_summary=GetPaymentSummary(credits),
        create_checkout=CreateCheckout(
            credits,
            payments,
            FakeCheckoutGateway(),
            settings.app_base_url,
        ),
        process_wompi_webhook=ProcessWompiWebhook(
            payments,
            WompiEventsVerifier(EVENTS_SECRET),
            True,
        ),
        payment_repository=payments,
    )
    return create_app(settings, services), payments


def test_credit_lookup_payment_and_signed_webhook_flow() -> None:
    application, payments = build_client()

    async def run_flow() -> None:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=application),
            base_url="http://testserver",
        ) as client:
            credits_response = await client.get(f"/api/v1/clientes/{CEDULA}/creditos")
            assert credits_response.status_code == 200
            assert credits_response.json()["creditos"][0]["numero_credito"] == CREDIT_NUMBER

            summary = await client.get(
                f"/api/v1/creditos/{CREDIT_NUMBER}/resumen-pago",
                params={"cedula": CEDULA},
            )
            assert summary.json()["cuota_a_pagar"] == "385409"
            assert summary.json()["total_para_pagar_credito"] == "2312454"

            checkout = await client.post(
                f"/api/v1/creditos/{CREDIT_NUMBER}/pagos",
                json={"cedula": CEDULA, "tipo_pago": "CUOTA"},
            )
            assert checkout.status_code == 201
            payment = checkout.json()
            assert payment["amount_in_cents"] == 38540900
            assert payment["reference"] in payments.intents

            event = signed_event(payment["reference"])
            webhook = await client.post("/api/v1/webhooks/wompi", json=event)
            assert webhook.status_code == 200
            assert webhook.json()["applied"] is True
            state = await client.get(f"/api/v1/pagos/{payment['reference']}")
            assert state.json()["status"] == "APPROVED"

            duplicate = await client.post("/api/v1/webhooks/wompi", json=event)
            assert duplicate.status_code == 200
            assert duplicate.json()["duplicate"] is True

    asyncio.run(run_flow())


def test_webhook_rejects_bad_signature() -> None:
    application, _ = build_client()
    event = signed_event("unknown")
    event["data"]["transaction"]["amount_in_cents"] = 2

    async def send() -> None:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=application),
            base_url="http://testserver",
        ) as client:
            assert (await client.post("/api/v1/webhooks/wompi", json=event)).status_code == 401

    asyncio.run(send())


def test_credit_lookup_does_not_find_credit_owned_by_another_document() -> None:
    application, _ = build_client()

    async def send() -> None:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=application),
            base_url="http://testserver",
        ) as client:
            response = await client.get(
                f"/api/v1/creditos/{CREDIT_NUMBER}/resumen-pago",
                params={"cedula": "1000000002"},
            )
            assert response.status_code == 404

    asyncio.run(send())
