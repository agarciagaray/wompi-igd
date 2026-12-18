# Backend — API de cartera y pagos Wompi

## Alcance actual

Backend de demostración construido con FastAPI, SQLAlchemy y MariaDB. Consulta créditos en una vista IGD, crea intentos para Web Checkout de Wompi Sandbox y actualiza el estado local al procesar webhooks firmados.

No autentica clientes ni aplica el recaudo al sistema contable del crédito. No debe conectarse a datos reales ni a credenciales de producción.

## Ejecución local

Desde la raíz del repositorio, prepara `.env` con base en `.env.example`, completa la configuración local y ejecuta:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

La aplicación inicia en `http://127.0.0.1:8000`. Al iniciar, crea las tablas de pagos que falten en `brevecredito` mediante `Base.metadata.create_all`; requiere permisos de creación en esa base. El adaptador IGD usa consultas `SELECT` parametrizadas.

## Swagger y OpenAPI

Swagger UI ya existe y FastAPI lo genera a partir de las rutas y esquemas del backend. No se usa Flasgger ni se necesita instalarlo.

- Swagger UI interactivo: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`
- OpenAPI JSON en vivo: `http://127.0.0.1:8000/openapi.json`
- Snapshot documental del esquema: [`openapi.json`](./openapi.json)

El snapshot se genera desde `app.openapi()` y debe regenerarse si cambian rutas, modelos o respuestas. Los endpoints del navegador de pago y los recursos estáticos no forman parte del esquema.

## Documentación

- [Arquitectura](./ARCHITECTURE.md)
- [Historial técnico](./HISTORIAL_TECNICO.md)
- [Endpoints](./ENDPOINTS.md)
- [Reporte de seguridad](./REPORTE_SEGURIDAD.md)
- [README del frontend](../../frontend/docs/README.md)

La guía de instalación, variables de entorno, flujo Sandbox y pruebas está también en el [README de la raíz](../../README.md).

## Verificación realizada

El 18 de diciembre de 2026 se ejecutó `.\.venv\Scripts\python.exe -m pytest -q`: **20 pruebas pasaron**. Las pruebas usan SQLite y dobles de prueba; no validan conectividad, permisos ni datos de las instancias MariaDB compartidas, ni hacen llamadas reales a Wompi.
