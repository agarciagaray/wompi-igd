# Endpoints del backend

Prefijo común: `/api/v1`. Los tipos de campo y esquemas interactivos están publicados en `/docs`; el documento OpenAPI es `/openapi.json`.

| Método | Ruta | Función |
|---|---|---|
| `GET` | `/health` | Confirma que el proceso responde. No verifica conectividad a bases de datos. |
| `GET` | `/clientes/{cedula}/creditos` | Lista créditos obtenidos de IGD para la cédula indicada. |
| `GET` | `/creditos/{credito_id}/resumen-pago?cedula={cedula}` | Comprueba la asociación cédula/crédito y devuelve cuota y saldo total. |
| `POST` | `/creditos/{credito_id}/pagos` | Reconsulta IGD, registra una intención y devuelve URL de Web Checkout. |
| `GET` | `/pagos/{reference}` | Devuelve el estado local y las transacciones asociadas a la referencia. |
| `POST` | `/webhooks/wompi` | Verifica y procesa eventos de Wompi. Acepta `X-Event-Checksum` cuando corresponda. |

## Contratos principales

### Consultar créditos

`cedula` debe tener entre 5 y 15 dígitos. Respuesta `200`:

```json
{
  "creditos": [
    {
      "numero_credito": "CR-000123",
      "cuota_pendiente": "385409",
      "saldo_total": "2312454",
      "moneda": "COP"
    }
  ]
}
```

Una lista vacía se devuelve si no hay resultados. Un valor de IGD inválido puede producir `502`.

### Resumen y creación de pago

El resumen requiere `cedula` como query param. La creación recibe JSON:

```json
{
  "cedula": "1000000001",
  "tipo_pago": "CUOTA"
}
```

`tipo_pago` admite `CUOTA` o `TOTAL`. La respuesta exitosa de creación es `201` e incluye `reference`, `amount_in_cents`, `currency` y `checkout_url`. El frontend no determina importe, referencia ni firma. El backend devuelve `404` para crédito no encontrado; la creación puede devolver `422` para monto no cobrable o `503` si la configuración de Checkout no está disponible.

El resumen devuelve `404` para crédito no asociado y `502` para importe inválido. Los errores de validación de parámetros/cuerpo son gestionados por FastAPI.

### Consultar estado

`GET /pagos/{reference}` devuelve la intención, monto, moneda, tipo y lista de transacciones (`transaction_id`, `status`, `payment_method_type`). Responde `404` si la referencia no existe. Es estado local; el retorno del navegador no lo actualiza ni confirma un pago.

### Webhook

El endpoint acepta un objeto JSON de hasta 512 KiB. Respuestas esperadas: `200` para evento aceptado/duplicado; `400` para JSON malformado; `401` para firma inválida; `413` para cuerpo demasiado grande; `503` si falta el secreto de eventos. Los eventos válidos pero no aplicables también se auditan y reciben `200`.

La verificación usa las propiedades listadas en la firma, el timestamp y el secreto de eventos configurado. Solo `transaction.updated` con intención registrada, monto/moneda coincidentes y estado admitido actualiza el pago. Los demás tipos no cambian la intención. Los detalles de firma deben contrastarse con la documentación vigente de Wompi antes de despliegue.

## Swagger

Abrir `http://127.0.0.1:8000/docs` con la aplicación en ejecución. FastAPI genera la especificación desde las rutas y modelos; no se utiliza Flasgger.
