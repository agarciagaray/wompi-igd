# Endpoints que consume el frontend

El frontend usa el API FastAPI bajo `/api/v1`, sin prefijo adicional en la ejecución local.

| Operación de interfaz | Solicitud | Uso |
|---|---|---|
| Consultar créditos | `GET /api/v1/clientes/{cedula}/creditos` | Poblar la lista de créditos. |
| Crear pago | `POST /api/v1/creditos/{credito_id}/pagos` | Solicitar una intención/URL firmada; el cuerpo envía `cedula` y `tipo_pago` (`CUOTA`/`TOTAL`). |
| Ver estado de retorno | `GET /api/v1/pagos/{reference}` | Mostrar el estado local registrado por webhook. |

El endpoint de resumen `GET /api/v1/creditos/{credito_id}/resumen-pago?cedula=...` existe en backend, pero la interfaz actual muestra los valores recibidos en la consulta de créditos y no lo consume.

La UI también es servida por `GET /demo/`; Wompi devuelve al navegador a `/resultado?reference=...`. Esa página no representa un endpoint de confirmación de pago.

## Swagger

La documentación interactiva es del backend: `http://127.0.0.1:8000/docs`. El esquema OpenAPI está en `http://127.0.0.1:8000/openapi.json`. Ver [documentación de endpoints backend](../../docs/backend/ENDPOINTS.md).
