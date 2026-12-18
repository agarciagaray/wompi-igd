# Reporte de seguridad — backend

## Clasificación y alcance

**Estado: prototipo de demostración, no apto para información real o producción.** Revisión documental y de código focalizada en rutas, límites de confianza, persistencia y pruebas del flujo de pago. No es una auditoría de infraestructura ni una certificación de seguridad. Las pruebas usan SQLite/mocks y no prueban controles del entorno desplegado.

## Controles observados

- El monto se vuelve a consultar en IGD y se calcula en servidor; el cliente solo elige `CUOTA` o `TOTAL`.
- Consultas IGD parametrizadas y adaptador documentado como solo lectura.
- Las llaves de integridad y eventos se configuran en servidor; Checkout valida URL del host oficial y prefijos Sandbox.
- Firma de eventos calculada usando las propiedades indicadas y comparación de checksum con `hmac.compare_digest`.
- Webhooks deduplicados y auditados; los cambios validan referencia, monto, moneda y estado.
- El retorno del navegador no se considera confirmación del pago.
- Se limita el tamaño del cuerpo del webhook a 512 KiB.
- `.env` está excluido por `.gitignore`; no se revisaron ni se reprodujeron aquí secretos locales.

## Riesgos y trabajo requerido

| Riesgo | Observación / acción antes de datos reales |
|---|---|
| Acceso a datos de clientes | No hay autenticación/autorización. La cédula es un identificador, no una prueba de identidad. Integrar identidad y validar que cada usuario puede consultar ese crédito. |
| Exposición de datos | Las rutas de consulta y estado no están restringidas por usuario. Publicar endpoints puede revelar cartera y referencias. Restringir acceso y minimizar datos expuestos. |
| Abuso/volumen | No se observa rate limiting. Aplicar límites por identidad/IP y protección operativa en el gateway. CORS no reemplaza autenticación ni evita llamadas directas. |
| Aplicación contable | El pago aprobado solo actualiza el registro local. Falta integrar una operación autorizada que aplique el recaudo y una conciliación idempotente. |
| Estado/recuperación | No hay reconciliación directa con Wompi, cola, política de retry ni herramienta para resolver eventos perdidos/fuera de orden. Diseñar recuperación y conciliación. |
| Persistencia/migraciones | `create_all` corre en el arranque y requiere permisos de DDL. Reemplazar por migraciones revisadas y permisos mínimos en despliegues. |
| Auditoría/privacidad | Se almacena payload completo del webhook, potencialmente con datos personales. Definir retención, acceso restringido, cifrado/backup y eliminación según política aplicable. |
| Configuración monetaria | Confirmar que los importes IGD están expresados en pesos COP y validar reglas/redondeo con el dueño de la fuente. |
| Sandbox | La aplicación no está preparada para llaves productivas. Mantener separación de ambientes y credenciales; no cambiar el prefijo Sandbox sin revisar el diseño completo. |

## Verificaciones ejecutadas

- Suite automatizada: **20 pruebas pasaron** el 18 de diciembre de 2026.
- Revisadas validaciones de firma, rechazo de eventos manipulados, deduplicación, montos y comportamiento ante estados tardíos.
- No se probaron controles de red, TLS/túnel, configuración real de MariaDB, usuarios/permisos, exposición pública ni gestión de secretos en un proveedor.

## Criterio de salida

No usar con clientes reales hasta resolver como mínimo autenticación/autorización, aplicación y conciliación del pago, migraciones y permisos mínimos, política de datos de auditoría, validación de unidades, configuración segura del entorno y pruebas de extremo a extremo en un ambiente controlado.
