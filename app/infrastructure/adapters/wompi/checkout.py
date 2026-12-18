from hashlib import sha256
from urllib.parse import urlencode, urlparse

from app.domain.ports import CheckoutGateway


def integrity_signature(
    reference: str,
    amount_in_cents: int,
    currency: str,
    integrity_secret: str,
) -> str:
    message = f"{reference}{amount_in_cents}{currency}{integrity_secret}"
    return sha256(message.encode("utf-8")).hexdigest()


class WompiCheckoutGateway(CheckoutGateway):
    def __init__(
        self,
        public_key: str,
        integrity_secret: str,
        checkout_url: str,
    ) -> None:
        self._public_key = public_key
        self._integrity_secret = integrity_secret
        self._checkout_url = checkout_url.rstrip("?")
        checkout = urlparse(self._checkout_url)
        if checkout.scheme != "https" or checkout.netloc != "checkout.wompi.co" or checkout.path != "/p/":
            raise ValueError("WOMPI_CHECKOUT_URL debe apuntar al Web Checkout oficial")

    def build_url(
        self,
        reference: str,
        amount_in_cents: int,
        redirect_url: str,
    ) -> str:
        if not self._public_key or not self._integrity_secret:
            raise RuntimeError("Wompi Sandbox no esta configurado")
        if not self._public_key.startswith("pub_test_") or not self._integrity_secret.startswith(
            "test_integrity_"
        ):
            raise RuntimeError("Esta demo solo acepta llaves Wompi Sandbox")
        query = urlencode(
            {
                "public-key": self._public_key,
                "currency": "COP",
                "amount-in-cents": amount_in_cents,
                "reference": reference,
                "signature:integrity": integrity_signature(
                    reference, amount_in_cents, "COP", self._integrity_secret
                ),
                "redirect-url": redirect_url,
            }
        )
        return f"{self._checkout_url}?{query}"
