---
patron: factura-renovacion-emitida-antes-del-cobro
area: suscripciones
estado: confirmado
tickets: [BO-18209]
primera_vez: 2026-12-22
ultima_revision: 2026-12-22
version_analizada: tortilla v5.161.1
---

# La renovación no se cobra, pero llega la factura de Billin

## Síntoma (como lo cuenta el usuario)

- «Me ha llegado la factura de la renovación y a la vez un correo de que no se ha podido cobrar.»
- Licencias: «No hemos podido renovar tus licencias» junto con el correo de la factura del pack. Planes: factura del plan sin cargo en la tarjeta.
- Afecta a planes y a packs de licencias de Stripe, no solo a licencias.

## Señales para reconocerlo

- En Stripe, la factura es `billing_reason: subscription_cycle`, sigue `open` (o acaba `void`/`uncollectible`) y tiene `attempt_count >= 1`.
- Existe una factura de Billin del negocio emisor My Expenses con `source: stripe` y `reference` = número de la factura de Stripe, emitida **segundos después** de `finalized_at` de Stripe y antes del primer `invoice.payment_failed`.
- Logs (contenedor `tortilla-consumer-*`): `[CreateMyExpensesInvoiceUseCase]: Successfully created My Expenses invoice: <doc> for payment provider invoice: <número Stripe>` e `Invoice email queued successfully`, unos 10 s después de `EVENTO MY_EXPENSES_STRIPE_INVOICE_READY` en `tortilla`.
- `paidStatus: NOT_PAID` en la factura de Billin **no** es señal: no está comprobado que las cobradas cambien a `PAID`.

## Causa

- `invoice.finalized` (Stripe lo envía ~1 h antes de intentar el cobro) publica `MY_EXPENSES_STRIPE_INVOICE_READY` para `SUBSCRIPTION_CYCLE` sin mirar si está pagada: `libs/stripe/src/webhooks/stripe-hooks.service.ts:368-385` (v5.161.1).
- `invoice.paid` solo factura `SUBSCRIPTION_CREATE`: `stripe-hooks.service.ts:106` (planes) y `:356` (licencias).
- El modelo solo exige `paid` a `subscription_create`: `modules/my-expenses-invoicing/src/domain/models/payment-invoice.model.ts:83-90`.
- Crear la factura y enviar el correo van juntos: `create-my-expenses-invoice.use-case.ts:81-98`.
- Desde BO-12032 (`278473a848`, 2025-12-23). Las licencias entraron en BO-16599 (`1dc02dcf6e`, 2026-11-24).

## Qué hacer

- Decisión de producto (2026-12-22, BO-18209): la factura de renovación se emite **solo al cobrar** (`invoice.paid`). Fix propuesto en `informes/BO-18209/prompt-implementacion.md`.
- No hay rectificativa automática para las facturas ya emitidas de renovaciones que nunca se cobran (no se tratan `invoice.voided` ni `invoice.marked_uncollectible`). Las decide Finanzas.
- Al cliente: no se le ha cobrado; que actualice la tarjeta y no vuelva a comprar.
- Abierto: `subscription_update`/`manual` también se facturan en `finalized` sin pago (hipótesis, sin probar).

## Historial

- 2026-12-22 · BO-18209 (QA, licencias en entorno de pruebas): mecanismo leído en código y confirmado en producción con una renovación de plan (factura de Billin enviada 10 s después de finalizar; Stripe con 2 cobros fallidos dos días después). Producción: 185–226 facturas de Stripe distintas con `payment_failed` al día (cota superior).
