from decimal import Decimal

from sqlalchemy import Column, MetaData, String, Table, create_engine
from sqlalchemy.pool import StaticPool

from app.domain.entities import PaymentIntent
from app.infrastructure.adapters.persistence.brevecredito.models import Base
from app.infrastructure.adapters.persistence.brevecredito.payment_repository import (
    MariaDBPaymentRepository,
)
from app.infrastructure.adapters.persistence.igd.credit_repository import (
    MariaDBCreditRepository,
)
from tests.helpers import CEDULA, CREDIT_NUMBER, verified_event


def sqlite_engine():
    return create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )


def test_igd_adapter_reads_credit_view_using_separate_database_engine() -> None:
    engine = sqlite_engine()
    metadata = MetaData()
    view_fixture = Table(
        "vista_cartera_pendiente",
        metadata,
        Column("cedula", String, nullable=False),
        Column("numero_credito", String, nullable=False),
        Column("total_pendiente_general", String, nullable=False),
        Column("saldo_total_calculado", String, nullable=False),
    )
    metadata.create_all(engine)
    with engine.begin() as connection:
        connection.execute(
            view_fixture.insert().values(
                cedula=CEDULA,
                numero_credito=CREDIT_NUMBER,
                total_pendiente_general="385409",
                saldo_total_calculado="2312454",
            )
        )

    credits = MariaDBCreditRepository(engine).list_by_cedula(CEDULA)

    assert len(credits) == 1
    assert credits[0].cuota_pendiente == Decimal("385409")
    assert credits[0].saldo_total == Decimal("2312454")
    engine.dispose()


def test_payment_adapter_records_and_deduplicates_signed_webhook() -> None:
    engine = sqlite_engine()
    Base.metadata.create_all(engine)
    repository = MariaDBPaymentRepository(engine)
    intent = PaymentIntent(
        reference="IGD-unique-test-reference",
        cedula=CEDULA,
        numero_credito=CREDIT_NUMBER,
        tipo_pago="CUOTA",
        amount_in_cents=38540900,
    )
    repository.create_intent(intent)
    event = verified_event(intent.reference)

    assert repository.apply_webhook(event) == {"duplicate": False, "applied": True}
    assert repository.apply_webhook(event) == {"duplicate": True, "applied": False}
    payment = repository.get_payment_status(intent.reference)
    assert payment is not None
    assert payment["status"] == "APPROVED"
    assert payment["transactions"][0]["transaction_id"] == "tx-test-1"
    engine.dispose()


def test_payment_adapter_audits_but_does_not_apply_amount_mismatch() -> None:
    engine = sqlite_engine()
    Base.metadata.create_all(engine)
    repository = MariaDBPaymentRepository(engine)
    intent = PaymentIntent(
        reference="IGD-mismatch-test",
        cedula=CEDULA,
        numero_credito=CREDIT_NUMBER,
        tipo_pago="CUOTA",
        amount_in_cents=38540900,
    )
    repository.create_intent(intent)
    event = verified_event(intent.reference, amount=1)

    result = repository.apply_webhook(event)

    assert result == {"duplicate": False, "applied": False}
    assert repository.get_payment_status(intent.reference)["status"] == "CREATED"
    engine.dispose()


def test_approved_payment_does_not_degrade_on_late_decline() -> None:
    engine = sqlite_engine()
    Base.metadata.create_all(engine)
    repository = MariaDBPaymentRepository(engine)
    intent = PaymentIntent(
        reference="IGD-no-degrade-test",
        cedula=CEDULA,
        numero_credito=CREDIT_NUMBER,
        tipo_pago="CUOTA",
        amount_in_cents=38540900,
    )
    repository.create_intent(intent)

    repository.apply_webhook(verified_event(intent.reference, status="APPROVED"))
    repository.apply_webhook(
        verified_event(intent.reference, status="DECLINED", transaction_id="tx-test-2")
    )

    assert repository.get_payment_status(intent.reference)["status"] == "APPROVED"
    engine.dispose()
