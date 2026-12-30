---
patron: ticket-api-ispaid-sin-cobro-pierde-estado
area: pagos
estado: confirmado
tickets: [BO-17687]
primera_vez: 2026-11-09
ultima_revision: 2026-12-17
version_analizada: tortilla v5.161.1
---

# Ticket creado por API con `isPaid: true` pasa a «no pagado» al editarlo

## Síntoma (como lo cuenta el usuario)

- Un ticket que llegó cobrado desde el TPV o la tienda (integración por API) aparece como «no pagado» o «pendiente de cobro».
- Suele ocurrir después de que alguien lo editara en la web, aunque solo cambiara la referencia o un texto.
- La pestaña Pagos está vacía.

## Señales para reconocerlo

En los datos (`get_document_timeline` o `search_entity documents`):

- `receiptStatus: IS_RECEIPT`, `source: api`, `lastSource: web` (o `api` cuando exista el `PUT` de BO-16976), `paidStatus: NOT_PAID`, `totalAmountFromPayments: 0` y ningún pago.
- Suele traer `paidAmount` igual al total y `total.amountDue: 0`: lo envió el integrador junto con `isPaid`.

En los logs:

- `pantumaca`: `HTTP POST /v1/invoices/sales-receipts` con `"isPaid":true` en el cuerpo. Se busca con `--texto "sales-receipts"` en el minuto del `createdAt`, porque la URL no lleva uuid. Si el cuerpo se trunca antes del campo, no se ve.
- `tortilla`: `PUT /documents/<id>` y un `DOCUMENT_UPDATED` con `totals` en `changes` «sin cambio real de valor». El documento queda con un `updatedAt` 1–2 s posterior, sin otra petición entre medias.

## Causa

Comprobado en código, logs y datos (v5.161.1):

1. El `POST` de ticket solo pone la marca: `libs/documents/src/v2/domain/services/transformers/document-base.transformer.ts:44-46`. El `POST` de factura sí crea el pago: `apps/pantumaca/src/documents/invoices/invoice.controller.ts:140-146`.
2. `PaymentStatusSubscriber.handleDocumentUpdated` recalcula cuando `changes.totals.total` está presente, no cuando cambia (`libs/payments/src/payment-status.subscriber.ts:108`). Sin pagos, `getNewPaymentStatus` devuelve `NOT_PAID` (`libs/documents/src/v2/domain/services/document-payment.service.ts:14-31`).
3. Una edición desde la web reescribe `totals` aunque no cambie, así que basta cualquier edición.

## Qué hacer

- Fix propuesto (sin aplicar; prompt en `informes/BO-17687/prompt-implementacion.md`, fuera de git):
  - A: recalcular solo si el total cambia respecto a `originalEntity`.
  - B: que el `POST` de ticket cree el pago, pendiente de que Producto lo valide.
- Datos: el cliente añade el cobro desde la web. No rellenar hacia atrás sin decisión de Producto: son miles de tickets con la marca.

## Historial

- 2026-12-17 · BO-17687 · ticket interno de la revisión de diseño de BO-16976. Confirmado con un caso real (creado 2026-11-06, degradado 2026-11-11 al editar solo la referencia). Alcance: unos 190 tickets al día con la marca sin cobro; 3 degradados en seis semanas.
