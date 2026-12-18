# API de cartera y pagos Wompi

![Python](https://img.shields.io/badge/Python-Backend-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-REST%20API-009688?logo=fastapi&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-ORM-D71F00)
![MariaDB](https://img.shields.io/badge/MariaDB-Persistence-003545?logo=mariadb&logoColor=white)
![Wompi](https://img.shields.io/badge/Wompi-Colombia%20Sandbox-6C3DFF)
![Frontend](https://img.shields.io/badge/Frontend-HTML%20%7C%20CSS%20%7C%20JavaScript-E34F26)
![Tests](https://img.shields.io/badge/Tests-pytest-0A9EDC?logo=pytest&logoColor=white)

> **Estado: demostración en Sandbox.** Permite consultar créditos desde IGD y crear intentos de pago de cuota o saldo total mediante Wompi Web Checkout. No tiene autenticación de clientes ni aplica recaudos al sistema contable. Usa únicamente datos ficticios y credenciales Sandbox.

## Contenido

- [Resumen](#resumen)
- [Tecnologías](#tecnologías)
- [Arquitectura y flujo](#arquitectura-y-flujo)
- [Requisitos y configuración](#requisitos-y-configuración)
- [Ejecución local](#ejecución-local)
- [API y Swagger](#api-y-swagger)
- [Pruebas](#pruebas)
- [Seguridad y alcance](#seguridad-y-alcance)
- [Documentación del proyecto](#documentación-del-proyecto)

## Resumen

El backend consulta la vista `vista_cartera_pendiente` de IGD, calcula el importe en servidor y genera una URL firmada para Web Checkout. Los intentos, transacciones y eventos se registran en la base `brevecredito`. El frontend es una interfaz estática servida por FastAPI.

La integración mantiene conexiones independientes para IGD y `brevecredito`. Las consultas a IGD son parametrizadas y de solo lectura; las escrituras de esta aplicación se limitan a sus tablas de pagos y auditoría en la base principal.

## Tecnologías

| Área | Tecnologías |
|---|---|
| Backend y API | Python, FastAPI, Pydantic, Uvicorn |
| Acceso a datos | SQLAlchemy, PyMySQL, MariaDB |
| Pagos | Wompi Colombia — Web Checkout Sandbox |
| Frontend | HTML, CSS y JavaScript sin framework |
| Pruebas | pytest, HTTPX y SQLite en memoria |
| API interactiva | Swagger UI y ReDoc generados por FastAPI |

## Arquitectura y flujo

```text
Navegador
   │
   ├── Interfaz estática: /demo/
   │
   ▼
FastAPI (/api/v1)
   ├── IGD: SELECT a vista_cartera_pendiente
   ├── brevecredito: intenciones, transacciones y eventos
   └── Wompi: Web Checkout y recepción de webhooks
```

1. El usuario consulta créditos asociados a una cédula.
2. Al iniciar un pago, el backend vuelve a consultar el crédito y determina el monto para `CUOTA` o `TOTAL`.
3. Persiste la intención, genera una referencia única y calcula la firma de integridad en el servidor.
4. El navegador redirige al Web Checkout de Wompi.
5. El webhook se verifica, se deduplica y se correlaciona con la intención y su monto/moneda.
6. El retorno del navegador muestra el estado local; **no confirma por sí mismo el pago**.

La consulta de IGD usa las columnas `cedula`, `numero_credito`, `total_pendiente_general` y `saldo_total_calculado`. `CUOTA` utiliza `total_pendiente_general`; `TOTAL`, `saldo_total_calculado`.

> **Supuesto por confirmar:** el código interpreta ambos importes de IGD como pesos COP y los convierte a centavos para Checkout. Confirma la unidad y el significado de los valores con el responsable de la fuente antes de usar cualquier dato real.

## Requisitos y configuración

- Windows y PowerShell (los comandos siguientes usan rutas de Windows).
- Python disponible mediante el lanzador `py`.
- Acceso y credenciales para las dos bases MariaDB del entorno de demostración.
- Credenciales Wompi Colombia **Sandbox**.

### 1. Crear entorno e instalar dependencias

Desde la raíz del repositorio:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
```

### 2. Completar variables locales

Configura en `.env` los valores correspondientes al entorno:

| Grupo | Variables |
|---|---|
| Base principal | `BREVECREDITO_DB_HOST`, `BREVECREDITO_DB_PORT`, `BREVECREDITO_DB_NAME`, `BREVECREDITO_DB_USER`, `BREVECREDITO_DB_PASSWORD` |
| Base IGD | `IGD_DB_HOST`, `IGD_DB_PORT`, `IGD_DB_NAME`, `IGD_DB_USER`, `IGD_DB_PASSWORD` |
| Wompi Sandbox | `WOMPI_PUBLIC_KEY`, `WOMPI_INTEGRITY_SECRET`, `WOMPI_EVENTS_SECRET`, `WOMPI_CHECKOUT_URL` |
| Aplicación | `APP_BASE_URL`, `CORS_ORIGINS` |

Usa para IGD un usuario MariaDB con permisos de solo lectura. Mantén secretos fuera del repositorio y no compartas el archivo `.env`. Para Web Checkout, esta demo no solicita una llave privada de Wompi.

Al iniciar, la aplicación utiliza `Base.metadata.create_all` para crear las tablas de pagos que falten en `brevecredito`. Esa base requiere permisos para crear tablas e índices. Verifica los hosts, permisos y nombres de base antes de conectar la aplicación; no se validó contra las bases compartidas.

## Ejecución local

Inicia la API:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

| Recurso | URL local |
|---|---|
| Aplicación de demostración | <http://127.0.0.1:8000/demo/> |
| Swagger UI | <http://127.0.0.1:8000/docs> |
| ReDoc | <http://127.0.0.1:8000/redoc> |
| Esquema OpenAPI | <http://127.0.0.1:8000/openapi.json> |

FastAPI genera Swagger y OpenAPI desde las rutas y esquemas del backend. No se utiliza Flasgger. También hay un [snapshot OpenAPI](./docs/backend/openapi.json) en la documentación; debe regenerarse cuando cambie el contrato de la API.

## API y Swagger

Base de las rutas: `/api/v1`.

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/health` | Estado del proceso; no comprueba conexión con las bases de datos. |
| `GET` | `/clientes/{cedula}/creditos` | Lista los créditos asociados a la cédula. |
| `GET` | `/creditos/{credito_id}/resumen-pago?cedula=...` | Devuelve cuota y saldo, validando cédula y crédito. |
| `POST` | `/creditos/{credito_id}/pagos` | Reconsulta IGD, persiste la intención y devuelve la URL de Checkout. |
| `GET` | `/pagos/{reference}` | Consulta el estado local y las transacciones asociadas. |
| `POST` | `/webhooks/wompi` | Verifica y procesa eventos recibidos de Wompi. |

Ejemplo del cuerpo para crear un pago:

```json
{
  "cedula": "1000000001",
  "tipo_pago": "CUOTA"
}
```

`tipo_pago` admite `CUOTA` o `TOTAL`. El navegador no envía el monto, la referencia ni la firma. Consulta [ENDPOINTS.md](./docs/backend/ENDPOINTS.md) o abre Swagger UI para ver los esquemas y respuestas.

## Pruebas

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

La suite usa SQLite en memoria y mocks; no accede a MariaDB ni llama a Wompi. Cubre, entre otros casos, las firmas, validación de importes, creación de Checkout, persistencia, eventos duplicados y correlación de monto/moneda.

## Seguridad y alcance

> [!WARNING]
> Este proyecto no está listo para producción. No lo conectes a datos reales ni uses llaves productivas.

- No hay autenticación ni autorización. CORS no protege la API frente a llamadas directas.
- La consulta y el estado de pagos no están restringidos a una identidad de cliente.
- La aplicación no contabiliza el recaudo en el crédito ni reconcilia automáticamente transacciones con Wompi.
- Antes de producción se requieren controles de identidad, permisos mínimos, migraciones formales, conciliación y recuperación, y una política de retención para los webhooks.
- Si expones la demo con un túnel, sus endpoints también quedan públicos. Hazlo únicamente con datos ficticios y Sandbox.
- Usa credenciales diferentes por ambiente y verifica la unidad y vigencia de los importes de IGD.

Para recibir eventos durante una prueba local, configura `APP_BASE_URL` con el host HTTPS temporal y crea un túnel:

```powershell
cloudflared tunnel --url http://127.0.0.1:8000
```

Registra en el Dashboard de Wompi Sandbox la URL `https://<hostname-del-tunel>/api/v1/webhooks/wompi` y configura el secreto correspondiente en `WOMPI_EVENTS_SECRET`. El hostname temporal puede cambiar al reiniciar el túnel.

## Documentación del proyecto

- Backend: [arquitectura](./docs/backend/ARCHITECTURE.md), [historial técnico](./docs/backend/HISTORIAL_TECNICO.md), [endpoints](./docs/backend/ENDPOINTS.md) y [reporte de seguridad](./docs/backend/REPORTE_SEGURIDAD.md).
- Frontend: [README](./frontend/docs/README.md), [arquitectura](./frontend/docs/ARCHITECTURE.md), [historial técnico](./frontend/docs/HISTORIAL_TECNICO.md), [endpoints consumidos](./frontend/docs/ENDPOINTS.md) y [reporte de seguridad](./frontend/docs/REPORTE_SEGURIDAD.md).

### Referencias oficiales de Wompi

Consultadas el 16 de diciembre de 2026:

- [Widget y Checkout Web](https://docs.wompi.co/docs/colombia/widget-checkout-web/)
- [Eventos](https://docs.wompi.co/docs/colombia/eventos/)
- [Transacciones](https://docs.wompi.co/docs/colombia/transacciones/)
- [Ambientes y llaves](https://docs.wompi.co/docs/colombia/ambientes-y-llaves/)

