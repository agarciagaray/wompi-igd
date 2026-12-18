from typing import Any

from sqlalchemy import Engine, create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.engine import URL
from sqlalchemy.orm import Session

from app.domain.entities import PaymentIntent, VerifiedWebhook
from app.infrastructure.adapters.persistence.brevecredito.models import (
    PaymentIntentModel,
    WompiTransactionModel,
    WompiWebhookEventModel,
)

FINAL_STATUSES = {"APPROVED", "DECLINED", "ERROR", "VOIDED"}


class MariaDBPaymentRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    @staticmethod
    def create_engine(url: URL) -> Engine:
        return create_engine(url, pool_pre_ping=True, pool_recycle=1800)

    def create_intent(self, intent: PaymentIntent) -> None:
        with self._engine.begin() as connection:
            connection.execute(
                PaymentIntentModel.__table__.insert().values(
                    reference=intent.reference,
                    cedula=intent.cedula,
                    numero_credito=intent.numero_credito,
                    tipo_pago=intent.tipo_pago,
                    amount_in_cents=intent.amount_in_cents,
                    currency=intent.currency,
                    status="CREATED",
                )
            )

    def get_payment_status(self, reference: str) -> dict[str, Any] | None:
        with self._engine.connect() as connection:
            intent = connection.execute(
                select(
                    PaymentIntentModel.reference,
                    PaymentIntentModel.numero_credito,
                    PaymentIntentModel.tipo_pago,
                    PaymentIntentModel.amount_in_cents,
                    PaymentIntentModel.currency,
                    PaymentIntentModel.status,
                ).where(PaymentIntentModel.reference == reference)
            ).mappings().first()
            if intent is None:
                return None
            transactions = connection.execute(
                select(
                    WompiTransactionModel.transaction_id,
                    WompiTransactionModel.status,
                    WompiTransactionModel.payment_method_type,
                )
                .where(WompiTransactionModel.reference == reference)
                .order_by(WompiTransactionModel.updated_at.desc())
            ).mappings().all()
        return {**dict(intent), "transactions": [dict(row) for row in transactions]}

    def apply_webhook(self, event: VerifiedWebhook) -> dict[str, Any]:
        try:
            with Session(self._engine) as session, session.begin():
                existing_event = session.execute(
                    select(WompiWebhookEventModel.id).where(
                        WompiWebhookEventModel.checksum == event.checksum
                    )
                ).first()
                if existing_event:
                    return {"duplicate": True, "applied": False}

                transaction = event.transaction
                session.execute(
                    WompiWebhookEventModel.__table__.insert().values(
                        checksum=event.checksum,
                        event_type=event.event_type,
                        event_timestamp=event.timestamp,
                        reference=transaction.reference if transaction else None,
                        transaction_id=transaction.transaction_id if transaction else None,
                        payload=event.payload,
                    )
                )

                if event.event_type != "transaction.updated" or transaction is None:
                    return {"duplicate": False, "applied": False}

                intent = session.execute(
                    select(PaymentIntentModel)
                    .where(PaymentIntentModel.reference == transaction.reference)
                    .with_for_update()
                ).scalar_one_or_none()
                if intent is None:
                    return {"duplicate": False, "applied": False}
                if (
                    intent.amount_in_cents != transaction.amount_in_cents
                    or intent.currency != transaction.currency
                    or transaction.status not in FINAL_STATUSES | {"PENDING"}
                ):
                    return {"duplicate": False, "applied": False}

                stored_transaction = session.get(
                    WompiTransactionModel, transaction.transaction_id
                )
                if stored_transaction and stored_transaction.reference != transaction.reference:
                    return {"duplicate": False, "applied": False}
                if stored_transaction is None:
                    stored_transaction = WompiTransactionModel(
                        transaction_id=transaction.transaction_id,
                        reference=transaction.reference,
                        status=transaction.status,
                        amount_in_cents=transaction.amount_in_cents,
                        currency=transaction.currency,
                        payment_method_type=transaction.payment_method_type,
                        status_message=transaction.status_message,
                    )
                    session.add(stored_transaction)
                elif stored_transaction.status != "APPROVED":
                    if stored_transaction.status not in FINAL_STATUSES or transaction.status == "APPROVED":
                        stored_transaction.status = transaction.status
                        stored_transaction.payment_method_type = (
                            transaction.payment_method_type or stored_transaction.payment_method_type
                        )
                        stored_transaction.status_message = (
                            transaction.status_message or stored_transaction.status_message
                        )

                statuses = session.execute(
                    select(WompiTransactionModel.status).where(
                        WompiTransactionModel.reference == transaction.reference
                    )
                ).scalars().all()
                statuses.append(stored_transaction.status)
                intent.status = self._aggregate_status(statuses)
                return {"duplicate": False, "applied": True}
        except IntegrityError:
            with self._engine.connect() as connection:
                duplicate = connection.execute(
                    select(WompiWebhookEventModel.id).where(
                        WompiWebhookEventModel.checksum == event.checksum
                    )
                ).first()
            if duplicate:
                return {"duplicate": True, "applied": False}
            raise

    @staticmethod
    def _aggregate_status(statuses: list[str]) -> str:
        if "APPROVED" in statuses:
            return "APPROVED"
        if "PENDING" in statuses:
            return "PENDING"
        return statuses[-1] if statuses else "CREATED"
