from decimal import InvalidOperation
from typing import Any

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import URL

from app.domain.entities import Credit
from app.domain.exceptions import InvalidCreditAmount

CREDIT_QUERY = text(
    """
    SELECT cedula, numero_credito, total_pendiente_general, saldo_total_calculado
    FROM vista_cartera_pendiente
    WHERE cedula = :cedula
    """
)
ONE_CREDIT_QUERY = text(
    """
    SELECT cedula, numero_credito, total_pendiente_general, saldo_total_calculado
    FROM vista_cartera_pendiente
    WHERE cedula = :cedula AND numero_credito = :numero_credito
    LIMIT 1
    """
)


class MariaDBCreditRepository:
    """Adaptador con consultas SELECT unicamente; nunca escribe en IGD."""

    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    @staticmethod
    def create_engine(url: URL) -> Engine:
        return create_engine(url, pool_pre_ping=True, pool_recycle=1800)

    def list_by_cedula(self, cedula: str) -> list[Credit]:
        with self._engine.connect() as connection:
            records = connection.execute(CREDIT_QUERY, {"cedula": cedula}).mappings().all()
        return [self._to_credit(dict(record)) for record in records]

    def get_by_cedula_and_number(self, cedula: str, numero_credito: str) -> Credit | None:
        with self._engine.connect() as connection:
            record = connection.execute(
                ONE_CREDIT_QUERY,
                {"cedula": cedula, "numero_credito": numero_credito},
            ).mappings().first()
        return self._to_credit(dict(record)) if record else None

    @staticmethod
    def _to_credit(record: dict[str, Any]) -> Credit:
        try:
            return Credit.from_record(record)
        except (ValueError, InvalidOperation) as exc:
            raise InvalidCreditAmount from exc
