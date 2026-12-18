# Arquitectura del frontend

## Componentes

- `frontend/index.html`: formulario de consulta, selección de crédito y panel de retorno.
- `frontend/styles.css`: presentación adaptable.
- `frontend/app.js`: solicitudes al backend, renderizado de importes y redirección al Checkout.

No hay dependencias de interfaz ni compilación. FastAPI sirve el frontend en `/demo/` y devuelve el mismo `index.html` para `/resultado`.

## Integración

```text
Navegador ── GET /api/v1/clientes/{cedula}/creditos
          ── POST /api/v1/creditos/{credito_id}/pagos
          ── redirección a Web Checkout de Wompi
          ── GET /api/v1/pagos/{reference} al regresar
```

El frontend y API se sirven bajo el mismo origen en la ejecución documentada. La API es responsable de autorizar los datos, determinar el monto, crear la referencia, firmar la URL y confirmar el estado local a partir del webhook. Hoy no hay autenticación en esa API: este reparto de responsabilidades no la reemplaza.

## Límites

- El navegador puede modificar cualquier valor presentado; los valores visibles no autorizan un cobro.
- El retorno y el parámetro `reference` solo sirven para consultar estado local, no son comprobante.
- No existe integración de la interfaz con la contabilización del crédito.
- CORS está limitado por configuración a los orígenes locales indicados, pero no controla clientes que llamen la API fuera del navegador.

## Especificación API

Swagger UI y OpenAPI se generan en el backend con FastAPI (`/docs` y `/openapi.json`). No existe ni se requiere Swagger/Flasgger en el código del frontend. Ver [ENDPOINTS.md](./ENDPOINTS.md).
