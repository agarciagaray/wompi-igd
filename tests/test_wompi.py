import pytest

from app.domain.exceptions import InvalidWebhookSignature
from app.infrastructure.adapters.wompi.checkout import integrity_signature
from app.infrastructure.security.wompi_events import WompiEventsVerifier
from tests.helpers import EVENTS_SECRET, signed_event


def test_integrity_signature_matches_wompi_documented_vector() -> None:
    assert integrity_signature(
        "sk8-438k4-xmxm392-sn2m",
        2490000,
        "COP",
        "prod_integrity_Z5mMke9x0k8gpErbDqwrJXMqsI6SFli6",
    ) == "37c8407747e595535433ef8f6a811d853cd943046624a0ec04662b17bbf33bf5"


def test_event_signature_uses_dynamic_properties_and_timestamp() -> None:
    verifier = WompiEventsVerifier(EVENTS_SECRET)
    event = signed_event("REF-1")

    parsed = verifier.verify(event, None)

    assert parsed.transaction is not None
    assert parsed.transaction.reference == "REF-1"
    assert parsed.transaction.status == "APPROVED"


def test_event_header_must_match_body_checksum_when_both_are_present() -> None:
    verifier = WompiEventsVerifier(EVENTS_SECRET)
    event = signed_event("REF-1")

    with pytest.raises(InvalidWebhookSignature):
        verifier.verify(event, "0" * 64)


def test_event_rejects_tampered_dynamic_property() -> None:
    verifier = WompiEventsVerifier(EVENTS_SECRET)
    event = signed_event("REF-1")
    event["data"]["transaction"]["status"] = "DECLINED"

    with pytest.raises(InvalidWebhookSignature):
        verifier.verify(event, None)


def test_header_checksum_can_be_used_without_body_checksum() -> None:
    verifier = WompiEventsVerifier(EVENTS_SECRET)
    event = signed_event("REF-1")
    checksum = event["signature"].pop("checksum")

    assert verifier.verify(event, checksum).checksum == checksum


def test_sandbox_verifier_rejects_production_event_environment() -> None:
    verifier = WompiEventsVerifier(EVENTS_SECRET)
    event = signed_event("REF-1")
    event["environment"] = "prod"

    with pytest.raises(InvalidWebhookSignature):
        verifier.verify(event, None)
