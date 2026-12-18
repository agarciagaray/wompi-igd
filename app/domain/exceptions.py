class CreditNotFound(Exception):
    """El credito no existe para el documento consultado."""


class InvalidCreditAmount(Exception):
    """El valor de cartera no se puede cobrar de forma segura."""


class PaymentNotFound(Exception):
    """No existe una intencion de pago para la referencia."""


class InvalidWebhookSignature(Exception):
    """La firma del evento no es valida."""
