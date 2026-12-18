# Frontend — demo de pago de crédito

## Estado

Cliente estático en HTML, CSS y JavaScript, sin framework ni proceso de build propio. FastAPI sirve estos archivos bajo `/demo/`; la pantalla de retorno de Checkout está en `/resultado`.

El frontend sirve como demostración de Sandbox con datos ficticios. No implementa autenticación ni debe usarse con datos reales.

## Flujo

1. Solicita una cédula y consulta créditos en el backend.
2. Permite escoger un crédito y ver cuota/saldo.
3. Envía cédula, crédito y `tipo_pago` al backend para crear un intento.
4. Comprueba que la URL recibida apunta a `https://checkout.wompi.co/p/` y redirige.
5. En el retorno, consulta el estado local; no interpreta el retorno como confirmación.

El monto, la referencia y la firma de Checkout se calculan y persisten en servidor. El frontend no se conecta directamente a MariaDB ni firma pagos.

## Ejecución y documentación del API

Iniciar el backend según el [README principal](../../README.md), luego abrir `http://127.0.0.1:8000/demo/`.

Swagger UI del backend: `http://127.0.0.1:8000/docs`. OpenAPI en vivo: `http://127.0.0.1:8000/openapi.json`. El frontend consume las rutas descritas en [ENDPOINTS.md](./ENDPOINTS.md); la interfaz Swagger pertenece al backend, no a la aplicación estática.

## Documentación frontend

- [Arquitectura](./ARCHITECTURE.md)
- [Historial técnico](./HISTORIAL_TECNICO.md)
- [Endpoints consumidos](./ENDPOINTS.md)
- [Reporte de seguridad](./REPORTE_SEGURIDAD.md)
