from __future__ import annotations

import json
import logging
from json import JSONDecodeError
from typing import Annotated, Any

from fastapi import APIRouter, HTTPException, Path, Query, Request, Response
from sqlalchemy.exc import SQLAlchemyError
from starlette.concurrency import run_in_threadpool

from app.domain.exceptions import (
    CreditNotFound,
    InvalidCreditAmount,
    InvalidWebhookSignature,
)
from app.infrastructure.web.dependencies import ApplicationServices
from app.infrastructure.web.schemas import (
    CreatePaymentRequest,
    CreatePaymentResponse,
    CreditListResponse,
    CreditResponse,
    PaymentStatusResponse,
    PaymentSummaryResponse,
)

logger = logging.getLogger("app.wompi")


def build_api_router() -> APIRouter:
    router = APIRouter()

    def services(request: Request) -> ApplicationServices:
        return request.app.state.services

    @router.get("/health", tags=["health"], summary="Estado del servicio")
    def health() -> dict[str, str]:
        return {"status": "ok", "environment": "sandbox"}

    @router.get(
        "/clientes/{cedula}/creditos",
        response_model=CreditListResponse,
        tags=["creditos"],
        summary="Consultar creditos asociados a una cedula",
        responses={200: {"description": "Lista vacia si no hay creditos asociados."}},
    )
    def list_credits(request: Request, cedula: Annotated[str, Path(pattern=r"^[0-9]{5,15}$")]) -> CreditListResponse:
        try:
            credits = services(request).list_credits.execute(cedula)
        except InvalidCreditAmount as exc:
            raise HTTPException(502, "La vista de cartera devolvio valores invalidos") from exc
        return CreditListResponse(
            creditos=[
                CreditResponse(
                    numero_credito=credit.numero_credito,
                    cuota_pendiente=credit.cuota_pendiente,
                    saldo_total=credit.saldo_total,
                )
                for credit in credits
            ]
        )

    @router.get(
        "/creditos/{credito_id}/resumen-pago",
        response_model=PaymentSummaryResponse,
        tags=["creditos"],
        summary="Consultar los valores para pagar un credito",
        description=(
            "La cuota usa total_pendiente_general y el pago total usa "
            "saldo_total_calculado. Se consulta IGD con cedula y numero_credito."
        ),
    )
    def get_payment_summary(
        request: Request,
        credito_id: Annotated[str, Path(min_length=1, max_length=100)],
        cedula: Annotated[str, Query(pattern=r"^[0-9]{5,15}$")],
    ) -> PaymentSummaryResponse:
        try:
            summary = services(request).get_payment_summary.execute(cedula, credito_id)
        except CreditNotFound as exc:
            raise HTTPException(404, "Credito no encontrado para la cedula indicada") from exc
        except InvalidCreditAmount as exc:
            raise HTTPException(502, "El credito no tiene un valor cobrable valido") from exc
        return PaymentSummaryResponse(
            numero_credito=summary.numero_credito,
            cuota_a_pagar=summary.cuota_a_pagar,
            total_para_pagar_credito=summary.total_para_pagar_credito,
            moneda=summary.moneda,
        )

    @router.post(
        "/creditos/{credito_id}/pagos",
        response_model=CreatePaymentResponse,
        status_code=201,
        tags=["pagos"],
        summary="Crear un intento de pago y obtener el Web Checkout",
        description=(
            "El importe se vuelve a consultar en IGD en el servidor. "
            "El navegador nunca decide el monto ni la firma."
        ),
        responses={
            201: {"description": "Intento persistido; redirigir al checkout_url."},
            404: {"description": "Credito no encontrado para la cedula indicada."},
            503: {"description": "Configuracion de Wompi Sandbox incompleta."},
        },
    )
    def create_payment(
        request: Request,
        body: CreatePaymentRequest,
        credito_id: Annotated[str, Path(min_length=1, max_length=100)],
    ) -> CreatePaymentResponse:
        try:
            checkout = services(request).create_checkout.execute(
                body.cedula,
                credito_id,
                body.tipo_pago,
            )
        except CreditNotFound as exc:
            raise HTTPException(404, "Credito no encontrado para la cedula indicada") from exc
        except InvalidCreditAmount as exc:
            raise HTTPException(422, "El credito no tiene un valor cobrable valido") from exc
        except RuntimeError as exc:
            raise HTTPException(503, str(exc)) from exc
        return CreatePaymentResponse(
            reference=checkout.reference,
            amount_in_cents=checkout.amount_in_cents,
            currency=checkout.currency,
            checkout_url=checkout.checkout_url,
        )

    @router.get(
        "/pagos/{reference}",
        response_model=PaymentStatusResponse,
        tags=["pagos"],
        summary="Consultar estado local de una referencia",
        description=(
            "Este estado cambia al recibir un webhook firmado. El retorno del navegador "
            "no confirma por si solo que el pago fue aprobado."
        ),
    )
    def payment_status(
        request: Request,
        reference: Annotated[str, Path(min_length=1, max_length=64)],
    ) -> PaymentStatusResponse:
        payment = services(request).payment_repository.get_payment_status(reference)
        if payment is None:
            raise HTTPException(404, "Referencia de pago no encontrada")
        return PaymentStatusResponse(**payment)

    @router.post(
        "/webhooks/wompi",
        tags=["webhooks"],
        summary="Recibir y validar eventos de Wompi",
        responses={
            200: {"description": "Evento valido recibido o ya procesado."},
            401: {"description": "Firma invalida."},
            503: {"description": "Secreto de eventos no configurado."},
        },
    )
    async def wompi_webhook(request: Request, response: Response) -> dict[str, Any]:
        max_body_size = 524288
        content_length = request.headers.get("content-length")
        if content_length and content_length.isdigit() and int(content_length) > max_body_size:
            raise HTTPException(413, "El evento excede el tamano permitido")
        raw_body = bytearray()
        async for chunk in request.stream():
            if len(raw_body) + len(chunk) > max_body_size:
                raise HTTPException(413, "El evento excede el tamano permitido")
            raw_body.extend(chunk)
        try:
            payload = json.loads(raw_body)
        except (JSONDecodeError, UnicodeDecodeError) as exc:
            raise HTTPException(400, "El cuerpo debe ser JSON valido") from exc
        if not isinstance(payload, dict):
            raise HTTPException(400, "El cuerpo JSON debe ser un objeto")
        try:
            result = await run_in_threadpool(
                services(request).process_wompi_webhook.execute,
                payload,
                request.headers.get("X-Event-Checksum"),
            )
        except InvalidWebhookSignature as exc:
            logger.warning("webhook_rejected", extra={"result": "invalid_signature"})
            raise HTTPException(401, "Firma de evento invalida") from exc
        except RuntimeError as exc:
            raise HTTPException(503, str(exc)) from exc
        logger.info(
            "webhook_received",
            extra={
                "event_type": payload.get("event", "unknown"),
                "result": "duplicate" if result["duplicate"] else "accepted",
            },
        )
        response.status_code = 200
        return {"ok": True, **result}

    return router
