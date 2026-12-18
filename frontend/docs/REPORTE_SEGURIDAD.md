# Reporte de seguridad — frontend

## Alcance

Revisión documental de los archivos estáticos y su integración. El frontend es una demo Sandbox, no un límite de seguridad y no es apto para operar con información real.

## Controles observados

- Renderiza mensajes y datos recibidos mediante `textContent` y crea opciones DOM con `Option`.
- Codifica cédula, crédito y referencia al construir rutas/consultas.
- Antes de redirigir, comprueba el origen HTTPS y ruta de Checkout de Wompi.
- No recibe ni genera secretos de integridad/eventos, ni decide el importe cobrado.
- El retorno informa que la aprobación debe confirmarse en el estado local.

## Riesgos y acciones

- La cédula y créditos no están protegidos por autenticación/autorización del backend. Ocultar controles en la interfaz no es una medida de acceso.
- Cualquier usuario puede alterar solicitudes desde DevTools o llamar directamente a la API; las validaciones de seguridad y permisos deben implementarse en servidor.
- `reference` del query string no debe tratarse como autorización o recibo. La página solo solicita estado local y este endpoint actualmente no exige sesión.
- No hay mecanismos frontend de rate limiting, que deben aplicarse en servidor/gateway.
- La demo permite publicar API y consulta mediante un túnel. Mantener solo datos ficticios y cerrar la exposición al terminar pruebas.
- La interfaz no informa ni registra la aplicación contable del recaudo; la confirmación no debe disparar entrega/registro por sí sola.

## Validación

La suite automatizada del backend pasó **20 pruebas** el 18 de diciembre de 2026. No se realizaron pruebas de navegador, accesibilidad, carga, CSP, despliegue ni pentest.
