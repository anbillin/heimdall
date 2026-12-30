# Conocimiento acumulado

Lo que se aprende investigando incidencias. La skill `/incidencia` lee este índice al empezar y abre solo los ficheros que le hacen falta.

Reglas para todo lo que hay aquí:

- Sin datos personales: solo síntomas, señales, uuid de ejemplo si son imprescindibles, rutas de código y claves de Jira.
- Cada afirmación sobre el código lleva `fichero:línea` y la versión en la que se leyó. El código cambia: antes de apoyarte en una nota, comprueba que sigue siendo cierta.
- Lo no comprobado se marca como hipótesis.
- Una línea por entrada en este índice; el detalle va en su fichero.

## Patrones (`patrones/`)

Fallos ya diagnosticados. Si el síntoma de un ticket coincide, comprueba primero las señales del patrón.

Estados: `hipótesis` (mecanismo sin reproducir) → `confirmado` (reproducido) → `fix en curso` → `corregido en vX.Y.Z` → `descartado`.

| Patrón | Síntoma en una frase | Área | Estado | Tickets |
|---|---|---|---|---|
| [pagos-multiples-factura-sin-cobrar](patrones/pagos-multiples-factura-sin-cobrar.md) | Tras pagar varias facturas a la vez, algunas siguen sin cobrar aunque su pago existe; el reintento duplica pagos | pagos | hipótesis | BO-18031, BO-17915 |
| [ticket-api-ispaid-sin-cobro-pierde-estado](patrones/ticket-api-ispaid-sin-cobro-pierde-estado.md) | Ticket creado por API con `isPaid: true` (marca sin cobro) pasa a «no pagado» en cuanto se edita desde la web | pagos | confirmado | BO-17687 |
| [descripcion-linea-desvincula-producto-sin-stock](patrones/descripcion-linea-desvincula-producto-sin-stock.md) | Las líneas con «Información adicional» propia no descuentan stock al emitir | stock | confirmado | BO-17977 |
| [api-linea-sin-productid-sin-stock](patrones/api-linea-sin-productid-sin-stock.md) | Documentos creados por API (p. ej. conector de Shopify de terceros) con SKU pero sin `productId` no descuentan stock; no es fallo de código | stock | confirmado | BO-18148 |
| [stripe-precio-antiguo-renovacion-plan-caduca](patrones/stripe-precio-antiguo-renovacion-plan-caduca.md) | Cada mes, días después de renovar, desaparece el contador de escaneos (se pierde el plan): `invoice.paid` falla con precio de Stripe antiguo; variante: suscripción corregida por SQL y asset sin regenerar | suscripciones | confirmado | BO-18149, BO-18226 |
| [shopify-ticket-sin-nif-en-facturacion](patrones/shopify-ticket-sin-nif-en-facturacion.md) | Pedidos de Shopify salen como ticket y no como factura porque el NIF no viene en la dirección de facturación | shopify | confirmado | BO-17716 |
| [stripe-pago-no-aplica-producto](patrones/stripe-pago-no-aplica-producto.md) | Paga un plan en Stripe (suscripción nueva o factura de plan superior) y la cuenta sigue con el anterior: `price` y producto no cuadran | suscripciones | confirmado | BO-18200 |
| [facturas-perdidas-fecha-emision-anterior](patrones/facturas-perdidas-fecha-emision-anterior.md) | «Emito y no se guardan»: facturas creadas en lote con fecha de emisión atrasada no salen en el listado del día; serie sin huecos; no es fallo | documentos | confirmado | BO-18195 |
| [licencia-liberada-antes-que-su-pack](patrones/licencia-liberada-antes-que-su-pack.md) | Licencias de clientes de una gestoría «se desasignan solas»; el panel suma packs caducados en «compradas»; el partner caduca suscripciones por API | licencias | confirmado | BO-18194, BO-18156 |
| [factura-renovacion-emitida-antes-del-cobro](patrones/factura-renovacion-emitida-antes-del-cobro.md) | La renovación de Stripe (plan o licencias) no se cobra, pero la factura de Billin ya se emitió y se envió al finalizar | suscripciones | confirmado | BO-18209 |
| [proveedor-bancario-caido](patrones/proveedor-bancario-caido.md) | Varios clientes no importan movimientos del banco a la vez: incidencia del proveedor (Afterbanks), no de tortilla; cómo medirla | bancos | confirmado | BO-18155 |
| [stripe-saldo-a-favor-retirado](patrones/stripe-saldo-a-favor-retirado.md) | El saldo a favor de una bajada de plan no se descuenta de la próxima renovación: alguien lo puso a 0 en Stripe; no es fallo de código | suscripciones | confirmado | BO-18246 |
| [conexion-bancaria-credenciales-rechazadas](patrones/conexion-bancaria-credenciales-rechazadas.md) | Una sola cuenta da siempre «Error al sincronizar los movimientos bancarios»: el banco rechaza las claves guardadas; hay que archivar y reconectar | bancos | confirmado | BO-18272 |
| [importacion-bancaria-cortada-por-tiempo](patrones/importacion-bancaria-cortada-por-tiempo.md) | La importación bancaria falla a ratos: la petición se corta a los 60 s (15 s del 19-11 al 02-12) y consta como 201 sin `contentLength` | bancos | confirmado | BO-18275 |
| [cuenta-partner-vencida-sin-renovacion](patrones/cuenta-partner-vencida-sin-renovacion.md) | «Cuenta cancelada» de DelSol (SDS): el partner ve una renovación, pero no llegó por la API; puede ser de otra cuenta con el mismo NIF | suscripciones | confirmado | BO-18274 |
| [abandonar-proceso-cancelar-no-sale](patrones/abandonar-proceso-cancelar-no-sale.md) | Creando una factura, «Ver configuración general» abre «Abandonar proceso» y «Cancelar» no lleva a Personalización | formulario de documentos | confirmado | BO-18265 |
| [albaran-no-hereda-valores-primera-factura](patrones/albaran-no-hereda-valores-primera-factura.md) | El albarán nuevo sale sin el recargo de equivalencia ni el IRPF de la primera factura; en presupuestos y proformas sí salen | formulario de documentos | confirmado | BO-18253 |
| [recargo-no-llega-a-presupuestos-proformas](patrones/recargo-no-llega-a-presupuestos-proformas.md) | El recargo de la primera factura no sale en presupuestos o proformas; en Verifactu, cada factura borra el recargo guardado en Personalización | formulario de documentos | confirmado | BO-18252 |

## Sistema (`sistema/`)

Cómo funciona cada área: entidades, campos que deben cuadrar, flujo y rutas de código. Evita redescubrirlo en cada incidencia. La skill `/refinamiento` también lo lee y lo amplía; sus notas citan el commit de `development`, no la versión desplegada.

| Área | Qué cubre |
|---|---|
| [pagos](sistema/pagos.md) | Pagos y su enlace con documentos; `paidStatus` y `totalAmountFromPayments`; marca de cobro sin pago (API) y recálculo al editar; pago múltiple; remesas; borrado; qué muestra cada pantalla |
| [stock](sistema/stock.md) | Cuándo se mueve el stock (`PRODUCT_STOCK_UPDATE`), qué tipos no descuentan, desvinculación de producto (`isDetachedFromProduct`) y su regla en gofre; API pública y Shopify nativo sin `productId` |
| [emision-verifactu](sistema/emision-verifactu.md) | Segmento fiscal (Invoice vs Document); emitir un borrador Verifactu; «Pendiente» y notificaciones de Hacienda; modal de Hacienda; envío múltiple y AsyncTask como plantilla de acciones en lote; «Seleccionar los N elementos» con filtros (selección invertida) |
| [firma-verifactu](sistema/firma-verifactu.md) | Activar Verifactu firmando el contrato de representación con OTP por SMS (TS Digital): flujo, callbacks y sus 400 normales, estado en datos, riesgo al reintentar |
| [bancos](sistema/bancos.md) | Importar movimientos: endpoint, proveedor, traducción de errores (doble factor frente a error del proveedor), línea base de errores; `lastSync` frente a `lastImportDate`; conectar, reconectar y archivar; en qué paso se queda una conexión y línea base |
| [emision-documentos-bai-navarra](sistema/emision-documentos-bai-navarra.md) | Emitir un borrador en BAI y Navarra: numeración, fecha, validaciones, envío a Hacienda foral, estados, avisos y las dos vistas del listado |
| [suscripciones](sistema/suscripciones.md) | Suscripción, assets y permisos del token; `endDate` de asset = `nextPaymentDate` + gracia; contador de OCR; webhooks de renovación de Stripe y su orden; reprecio 2026 y `stripe_price`; `invoice.paid` con suscripción ya existente no cambia el producto; precio ↔ producto; qué regenera los assets y qué no; `updatedAt` como auditoría; facturación de My Expenses: qué webhook emite cada factura (`finalized` frente a `paid`); saldo a favor y próxima factura |
| [licencias](sistema/licencias.md) | Packs de licencias de gestoría: asignación (el pack que caduca antes), liberación diaria por la fecha de la suscripción, API del partner, renovación, resumen del panel |
| [numeracion-series](sistema/numeracion-series.md) | Series legacy: el número se asigna al guardar; el siguiente número del formulario; cómo comprobar huecos; `issuedDate` libre en legacy |
| [shopify](sistema/shopify.md) | Webhook de pedidos (pantumaca), de dónde sale el NIF, cuándo es factura o ticket, pasar de ticket a factura; líneas sin producto; conectores de terceros (`source: api`) |
| [usuarios-negocios](sistema/usuarios-negocios.md) | Usuarios en varios negocios, roles, altas por API de la gestoría, invitaciones, transferencia de propiedad; no hay fusión de negocios |
| [formulario-documentos](sistema/formulario-documentos.md) | Formulario de creación en gofre: «Ver configuración general», variantes del modal «Abandonar proceso», aviso y almacenamiento del autoguardado, redirección tras crear borrador; valores por defecto de recargo e IRPF por tipo de documento y quién los escribe |

## Herramientas

[herramientas.md](herramientas.md): consultas que funcionan y limitaciones conocidas de `gofrera-mcp`, `scripts/logs.py`, Cloud Logging y Jira.
