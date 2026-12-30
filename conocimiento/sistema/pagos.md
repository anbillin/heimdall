---
area: pagos
version_leida: tortilla v5.161.1, gofre v1.289.1
ultima_revision: 2026-12-17
---

# Pagos

Leído en las investigaciones de BO-18031, BO-17915 y BO-17687. Comprueba las líneas antes de apoyarte en ellas si la versión desplegada ha cambiado.

## Entidades y campos

- `Payment` (`libs/entities/src/payment/models/payment.entity.ts`): pertenece al negocio por `owner`; se enlaza con documentos por `documents` (muchos a muchos) y con facturas Verifactu por `invoices`. Estado `LINKED` cuando está enlazado. El borrado es lógico (`deletedAt`).
- En el documento, el estado de cobro son columnas guardadas, no un cálculo:
  - `paidStatus`: `NOT_PAID`, `PARTIALLY_PAID` o `PAID` (`libs/entities/src/document/enums/paid-status.enum.ts`).
  - `totalAmountFromPayments`: suma acumulada de pagos.
  - `hasCustomTotals` pasa a `true` al registrar un pago.
- `isPaid`, `paidAmount` y `totals.paidAmount` **no** los toca el flujo de pagos: pueden quedar en `false` / 0 con la factura cobrada. No son señal de fallo.
- `Document.version` es la versión del esquema, no bloqueo optimista: no hay protección contra escrituras concurrentes.

## Invariante que debe cumplirse

Para cada documento: `totalAmountFromPayments` = suma de `amount` de sus pagos vivos, y `paidStatus` coherente con esa suma frente al total. Si no se cumple, hay una escritura perdida o un pago duplicado.

## Qué muestra cada pantalla (gofre)

- Listado de facturas: "Cobrada" sale de `paidStatus` (el backend lo convierte en `statusInfo`, `libs/entities/src/document/map/get-document.map.ts:325-327`; el front lo pinta en `src/modules/Documents/List/components/DocumentList.tsx:167`).
- Pestaña Pagos: lista las filas de `payments`.
- Por eso pueden no coincidir: una mira la columna del documento y la otra los pagos.

## Pago de varios documentos a la vez

- Ruta: `POST /payments/multiple` (`apps/tortilla-api/src/payments/controllers/payment.controller.ts:82-111`), con los documentos en `query[id][$in]`. Límite de 100.
- Caso de uso: `libs/payments/src/use-cases/create-multiple/create-multiple-payments.use-case.ts`.
  - Descarta documentos cuyo `paidStatus` guardado ya es `PAID` (`…/transformers/documents-multiple-payments-to-create-payments-inputs.transform.ts:19-23`). El importe de cada pago es total menos `totalAmountFromPayments` guardado.
  - Guarda en paralelo (`Promise.allSettled`) dentro de una única transacción (líneas 151-170), con un solo `EntityManager` compartido (`libs/repository/src/base.repository.ts:139-147`).
  - Si un pago falla, solo se registra en el log y la transacción hace commit (172-181).
  - Los mensajes "executing saveAll" y "Batch save completed successfully" se escriben siempre; `saveAll` no se llama.
- Por cada pago (`libs/payments/src/use-cases/save-payment.helper.ts:26-51`): carga el documento, recalcula (`libs/payments/src/domain/services/payments.service.ts:76-110`), guarda el documento (`modules/payment-linked-documents/src/infrastructure/adapters/payment-linked-documents.repository.ts:165-180`) y guarda el pago. Cada guardado es un `persistAndFlush`.
- `totalAmountFromPayments` nuevo = importe del pago + valor guardado. No se recalcula desde los pagos salvo al editar (`recalculateTotalAmountFromPayments`).
- La validación de importe máximo también usa la columna guardada (`libs/payments/src/domain/services/validators/payment.validator.ts:63-98`).

## Remesas

- Completar una remesa (`PUT /remittances/:id/set-status`) usa el mismo caso de uso múltiple, con `disablePaidStatusCheck: true` y sin validar el importe máximo (`libs/remittances/src/use-cases/set-remittance-status/set-one-remittance-status.use-case.ts:94-112`).
- Por eso una factura ya cobrada recibe otro pago y `totalAmountFromPayments` supera el total. Visto en BO-17915 (25 facturas). Sin confirmar con Producto si es lo deseado.
- Se distingue del fallo del pago múltiple porque el pago lleva `remittance` y `method: DIRECT_DEBIT`.

## Eventos y logs de esta área

- Por cada pago: `PAYMENT_CREATED`. Por cada documento: `DOCUMENT_UPDATED`, cuyo `changes` correcto contiene `totalAmountFromPayments`, `hasCustomTotals`, `paidStatus` y `updatedAt`.
- `concepts` aparece a veces en `changes` sin haber cambiado de valor: no es una edición del usuario. En un pago múltiple es la señal de que se pierden los campos de pago (ver el patrón).
- Los eventos se emiten después de la línea HTTP de la petición, unos milisegundos más tarde.
- Borrado desde la web: `DELETE /payments` con los ids en el cuerpo. Máximo 100, no borra los conciliados y **no recalcula la factura** (`libs/payments/src/use-cases/delete/delete-payment-list.use-case.ts`): si se borra su único pago, sigue como cobrada. No se ha visto evento `PAYMENT_DELETED`.
- El detalle de un documento consulta sus pagos con `GET /payments?query[documents][$in]…`.

## Marca de cobro sin pago (API pública) — BO-17687, v5.161.1

- `paidStatus` puede ser una **marca** sin pagos detrás. `POST /v1/invoices/sales-receipts` con `isPaid: true` la pone y no crea pago (`libs/documents/src/v2/domain/services/transformers/document-base.transformer.ts:44-46`). `POST /v1/invoices` sí crea un pago `NOT_CONFIRMED` por el total si no es borrador (`apps/pantumaca/src/documents/invoices/invoice.controller.ts:140-146`).
- Recálculo tras editar: `PaymentStatusSubscriber.handleDocumentUpdated` (`libs/payments/src/payment-status.subscriber.ts:105-136`) se dispara si `changes.totals.total` **está presente**, no si cambia. Las ediciones desde la web siempre lo traen. Hay otro recálculo en `update-invoice.use-case.ts:570-588`, que solo actúa si cambia `totalAmount`.
- `getNewPaymentStatus` (`libs/documents/src/v2/domain/services/document-payment.service.ts:10-32`): sin pagos → `NOT_PAID`; pagos ≥ total → `PAID`; si no → `PARTIALLY_PAID`. Ignora la marca.
- `POST /v1/payments` (API pública) desactiva la validación de importe máximo (`apps/pantumaca/src/payments/payment.controller.ts:49-55`): un pago extra se suma y no se rechaza.
- Los integradores suelen crear el ticket sin `isPaid` y llamar a `POST /v1/payments` 1 s después. Se ve en `DOCUMENT_UPDATED` como `paidStatus: NOT_PAID -> PAID` o `-> PARTIALLY_PAID`.
- La API pública corre en el contenedor `pantumaca`, no en `tortilla`; la web, en `tortilla`.
- La ruta Verifactu de tickets (`modules/invoices`) no acepta `isPaid`.

## Preguntas abiertas

- Nombre de la tabla pivote documento–pago y de sus columnas (hace falta para medir el alcance con SQL).
- Si el pago individual (`POST /payments`) comparte el mismo riesgo: usa el mismo `savePayment`, pero sin paralelismo; sin comprobar.
- ¿Admiten los tickets de la API totales negativos? Afecta a crear el pago desde el documento (`payment.validator.ts:55-60` rechaza importes negativos). Sin comprobar (BO-17687).
