# Arquitectura del backend

## Vista general

```text
Navegador (frontend estático)
        │ HTTP same-origin
        ▼
FastAPI — app/infrastructure/web
        │
        ├── Casos de uso — app/application
        │     ├── consultar créditos / resumen
        │     ├── crear intento de Checkout
        │     └── verificar y procesar webhook
        │
        ├── MariaDB IGD — lectura de vista
        ├── MariaDB brevecredito — intención, transacción y auditoría
        └── Wompi Web Checkout — URL con firma de integridad
```

El proyecto separa dominio, casos de uso y adaptadores. FastAPI construye servicios concretos en `app/infrastructure/web/services.py`; los puertos de repositorio y Checkout están definidos en `app/domain/ports.py`.

## Componentes y responsabilidades

- `app/domain/`: modelos de dominio y excepciones.
- `app/application/`: consulta de cartera, validación de importes, creación de pago y orquestación del webhook.
- `app/infrastructure/adapters/persistence/igd/`: lectura parametrizada de `vista_cartera_pendiente`.
- `app/infrastructure/adapters/persistence/brevecredito/`: persistencia de intentos, transacciones y webhooks.
- `app/infrastructure/adapters/wompi/`: construcción de URL y firma SHA-256 de integridad.
- `app/infrastructure/security/`: validación de la firma de eventos a partir de `signature.properties`.
- `app/infrastructure/web/`: rutas, esquemas y ensamblaje de servicios.
- `frontend/`: cliente HTML/CSS/JavaScript, servido bajo `/demo/`.

## Almacenamiento y flujo

Hay dos conexiones independientes. IGD se consulta con `cedula` y, cuando aplica, `numero_credito`; el adaptador no escribe en IGD. `brevecredito` recibe las tablas `wompi_payment_intents`, `wompi_transactions` y `wompi_webhook_events`.

1. El cliente solicita créditos por cédula.
2. Para crear un pago, el backend vuelve a consultar el crédito y escoge el importe de cuota o saldo total.
3. Convierte el valor COP a centavos, crea una referencia, persiste la intención y calcula la firma de integridad en servidor.
4. El navegador redirige al Web Checkout de Wompi.
5. El webhook se verifica, se deduplica por checksum y se registra para auditoría. Solo se aplica a una intención existente cuando coinciden importe y moneda.
6. El retorno del navegador no confirma el pago. El estado local se consulta en la API y depende de eventos procesados.

## Alcance y dependencias operativas

- No hay integración que contabilice el recaudo en el crédito.
- El sistema no autentica ni autoriza a quien consulta una cédula.
- No se implementa una consulta de transacción a Wompi ni un proceso de conciliación/reintento.
- Las tablas se crean al iniciar la app con `create_all`; no hay migración versionada.
- La unidad de los importes de IGD debe confirmarse como pesos antes de operar con datos distintos a los ficticios.
- La aplicación está restringida por configuración a credenciales de Wompi Sandbox.

## Contratos de API

Swagger UI, ReDoc y OpenAPI se generan desde FastAPI: `/docs`, `/redoc` y `/openapi.json`. El inventario funcional está en [ENDPOINTS.md](./ENDPOINTS.md); el snapshot es [openapi.json](./openapi.json).
