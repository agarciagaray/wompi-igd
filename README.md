# API de cartera y pagos Wompi

Proyecto de demostracion para consultar creditos desde IGD y generar pagos de cuota o de saldo total usando Wompi Web Checkout en Sandbox.

> **Solo datos ficticios.** Esta demo no autentica a sus clientes. No la conectes a una base con informacion real ni uses llaves de produccion. Cloudflare Tunnel publica tambien los endpoints de consulta y creacion de pagos.

## Arquitectura

```text
app/
  domain/                         Entidades, puertos y errores
  application/                    Casos de uso
  infrastructure/
    adapters/persistence/igd/     Lectura SELECT de la vista IGD
    adapters/persistence/brevecredito/
                                    Intenciones, transacciones y auditoria
    adapters/wompi/               Web Checkout y firma de integridad
    security/                     Verificacion dinamica del webhook
    web/                          API FastAPI, esquemas y servicios
frontend/                         HTML, CSS y JavaScript sin frameworks
tests/                            Pruebas unitarias, API y adaptadores SQLite
```

Los motores SQLAlchemy de `IGD` y `brevecredito` se crean por separado. El adaptador IGD contiene solo consultas parametrizadas `SELECT` a `vista_cartera_pendiente`; no hay sesiones compartidas ni consultas cruzadas. Las escrituras de esta integracion se limitan a las tablas nuevas `wompi_payment_intents`, `wompi_transactions` y `wompi_webhook_events` en la base principal.

La demo registra y actualiza el estado de cada pago en `brevecredito`. **No modifica el saldo ni aplica el recaudo en el sistema contable del credito**: no se proporciono una tabla, procedimiento o API autorizada para contabilizar ese movimiento. Antes de produccion hay que definir e integrar esa operacion.

## Supuestos confirmados/configurados

- Vista IGD: `vista_cartera_pendiente`.
- Columnas: `cedula`, `numero_credito`, `total_pendiente_general`, `saldo_total_calculado`.
- `total_pendiente_general` se usa para la opcion `CUOTA`; `saldo_total_calculado` para `TOTAL`.
- **Supuesto de unidades:** los dos importes de IGD estan expresados en pesos COP. La API los devuelve en pesos y convierte a centavos (`pesos * 100`) para la firma y Checkout. Confirma la unidad antes de usar datos distintos de los ficticios.
- Principal `brevecredito`: host `167.86.114.40`, puerto `4309`, base `igdcreditonube_dev`. El usuario de BD debe completarse en `.env`.
- Secundaria `IGD`: host `127.0.0.1`, puerto `3306`, base `dlyz`, usuario `igdamin`.
- Wompi: Sandbox. El codigo rechaza credenciales que no correspondan a llaves Sandbox.

## Instalacion en Windows

1. Crea el entorno e instala dependencias desde PowerShell:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements-dev.txt
   Copy-Item .env.example .env
   ```

2. Completa en `.env` las credenciales de ambas bases y las llaves de Wompi Sandbox. No pegues secretos en el repositorio. Usa para IGD un usuario MariaDB con permisos `SELECT` unicamente.

3. Inicia la API:

   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```

4. Abre <http://127.0.0.1:8000/demo/>. La documentacion OpenAPI esta en <http://127.0.0.1:8000/docs>.

Al iniciar, la aplicacion crea las tres tablas de pagos/auditoria faltantes en `brevecredito` con `create_all`; no altera ni elimina tablas existentes. El usuario MariaDB principal necesita permisos para crear esas tablas e indices. No ejecutamos la app contra las bases compartidas: verifica conexion, permisos y nombres con tu `.env` antes de iniciar.

## Variables de entorno

`.env.example` contiene los nombres y los valores no secretos conocidos:

- `BREVECREDITO_DB_HOST`, `BREVECREDITO_DB_PORT`, `BREVECREDITO_DB_NAME`, `BREVECREDITO_DB_USER`, `BREVECREDITO_DB_PASSWORD`
- `IGD_DB_HOST`, `IGD_DB_PORT`, `IGD_DB_NAME`, `IGD_DB_USER`, `IGD_DB_PASSWORD`
- `WOMPI_PUBLIC_KEY` (`pub_test_...`)
- `WOMPI_INTEGRITY_SECRET` (`test_integrity_...`)
- `WOMPI_EVENTS_SECRET` (`test_events_...`)
- `WOMPI_CHECKOUT_URL` (por defecto, `https://checkout.wompi.co/p/`)
- `APP_BASE_URL` y `CORS_ORIGINS`

Las llaves privadas de Wompi no se requieren para Web Checkout y no se solicitan.

## API

Base: `/api/v1`.

| Metodo | Ruta | Uso |
|---|---|---|
| `GET` | `/health` | Estado del proceso |
| `GET` | `/clientes/{cedula}/creditos` | Lista creditos de la vista IGD |
| `GET` | `/creditos/{credito_id}/resumen-pago?cedula=...` | Devuelve cuota y total, verificando cedula + numero de credito |
| `POST` | `/creditos/{credito_id}/pagos` | Reconsulta IGD, persiste referencia unica y genera URL firmada de Checkout |
| `GET` | `/pagos/{reference}` | Estado local actualizado por eventos firmados |
| `POST` | `/webhooks/wompi` | Verifica y procesa `transaction.updated` |

Ejemplo de creacion de pago:

```json
{
  "cedula": "1000000001",
  "tipo_pago": "CUOTA"
}
```

`tipo_pago` acepta `CUOTA` o `TOTAL`. El frontend no envia monto, moneda, referencia ni firma. Un intento nuevo obtiene una referencia aleatoria distinta; las referencias se guardan antes de mostrar Checkout.

## Flujo de pago

1. La pagina solicita la cedula y lista creditos consultando IGD.
2. Al seleccionar un credito, muestra los dos valores entregados por la vista.
3. Al iniciar el pago, el backend vuelve a consultar cedula + numero de credito y determina el monto autorizado.
4. Se genera una referencia unica, se guarda una intencion en `brevecredito` y se calcula la firma de integridad en servidor. La pagina redirige al Web Checkout de Wompi.
5. El retorno del navegador solo muestra el estado local. No se toma como confirmacion.
6. El webhook con firma valida se persiste una sola vez; la transaccion se correlaciona por referencia y se valida contra monto y moneda registrados.

**Documentado por Wompi:** Web Checkout usa una referencia unica, `amount-in-cents`, `currency`, llave publica y `signature:integrity`; la firma de integridad es SHA-256 de referencia + monto en centavos + moneda + secreto de integridad. Wompi permite incluir `redirect-url`; su guia indica consultar el estado desde el backend y recomienda configurar webhooks.  
**Documentado por Wompi:** la firma de eventos concatena, en el orden de `signature.properties`, los valores correspondientes de `data`, el `timestamp` y el secreto de eventos, y compara SHA-256 con `signature.checksum` o `X-Event-Checksum`. Los reintentos de eventos pueden ocurrir hasta tres veces durante 24 horas si el servidor no responde `200`.  
**Recomendacion de arquitectura / ingenieria:** se deduplica cada evento firmado mediante checksum persistido, se evita degradar una transaccion ya aprobada y se guardan los eventos recibidos para auditoria. La guia revisada no establece una antiguedad maxima del timestamp; no se descartan eventos solo por edad.

## Webhook con Cloudflare Tunnel

La demo es publica con datos ficticios. Configura `APP_BASE_URL` con el hostname HTTPS que te asigne el tunel y reinicia la API:

```powershell
cloudflared tunnel --url http://127.0.0.1:8000
```

En el Dashboard Wompi, ambiente **Sandbox**, registra:

```text
https://<hostname-del-tunel>/api/v1/webhooks/wompi
```

Configura en la misma cuenta Sandbox el secreto `test_events_...` en `WOMPI_EVENTS_SECRET`. La URL del tunel temporal cambia al reiniciarlo. CORS solo permite los origenes locales configurados; la pagina servida bajo `/demo/` comparte origen con la API.

## Pruebas

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Las pruebas usan SQLite en memoria y mocks; no acceden a MariaDB ni llaman a Wompi. Cubren la firma oficial de integridad, propiedades dinamicas de eventos, checksum por header, firma invalida, montos de IGD, creacion de Checkout, persistencia, monto/moneda y webhook duplicado.

## Seguridad y paso a produccion

- La demo no tiene autenticacion porque se confirmo unicamente el uso publico con datos ficticios. CORS no es autenticacion.
- No habilites este proyecto con datos reales ni llaves de produccion. Para clientes reales integra el mecanismo de identidad/autorizacion de tu aplicacion y limita por usuario la consulta del credito.
- Separa el endpoint de webhook y configura HTTPS; conserva el secreto de eventos solo en servidor.
- Revisa los permisos de DB: IGD solo `SELECT`; `brevecredito` con privilegio minimo para las tres tablas de esta integracion.
- Define una migracion formal antes de despliegues productivos; el `create_all` automatico es para esta demo.
- Define una politica de retencion y acceso para `wompi_webhook_events`: el payload firmado puede contener datos personales.
- Define el procedimiento autorizado que aplica el recaudo al credito y concilia discrepancias, pagos pendientes y eventos fuera de orden.
- Verifica que los importes de IGD esten en pesos COP y que el valor total represente el total vigente a cobrar.
- Prueba Sandbox y callbacks duplicados antes de operar. Usa llaves y URL de eventos diferentes para cada ambiente.

### Fuentes oficiales consultadas (16 de diciembre de 2026)

- [Widget & Checkout Web](https://docs.wompi.co/docs/colombia/widget-checkout-web/)
- [Eventos](https://docs.wompi.co/docs/colombia/eventos/)
- [Transacciones](https://docs.wompi.co/docs/colombia/transacciones/)
- [Ambientes y llaves](https://docs.wompi.co/docs/colombia/ambientes-y-llaves/)

