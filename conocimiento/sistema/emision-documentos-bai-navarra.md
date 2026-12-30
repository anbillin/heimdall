---
area: emision-documentos-bai-navarra
version_leida: development tortilla 688b51ac7 (2026-12-15), gofre f6f61583 (2026-12-16)
ultima_revision: 2026-12-16
---

# Emisión de borradores en BAI y Navarra (entidad `Document`)

Leído en el refinamiento de BO-18137 y BO-18042. Verifactu va aparte: [emision-verifactu](emision-verifactu.md).

## API

- `POST /document-drafts/:id/issue` (`apps/tortilla-api/src/document/controllers/document-draft.controller.ts:176-248`): solo necesita el id; conserva el id del borrador; scope `subscription::editor` y `NoVerifactuGuard`. No filtra `documentType`.
- `emit` (`libs/documents/src/document-mutation/document-mutation.service.ts:364-447`) usa dos transacciones: estado, fecha y número; después, envío a Hacienda. **Si falla la segunda, la factura queda emitida.**
- `DRAFT` se comprueba fuera de la transacción: posible doble emisión concurrente (**hipótesis**, sin reproducir).
- `?dry=true` puede guardar el documento como `REJECTED` si faltan datos fiscales (`libs/digital-documents/src/services/digital-documents-context-builder.service.ts:50-69`).

## Número y fecha

- Borrador: `code = 0` siempre (`document-mutation.service.ts:75,144`); se ve solo la serie.
- Al emitir: máximo + 1 sin bloqueo (`libs/document-series/src/services/document-series.service.ts:276-303`). Índice único solo para `INVOICE` emitidas; conflicto → `code-used-before`.
- Fecha: día del borrador (`get-issued-date-time-on-emit.ts`). En BAI, siempre hoy. No se ha encontrado comprobación contra la última factura de la serie.

## Validaciones (`libs/documents/src/document-checker/document-checker.service.ts`)

- Navarra y resto sin proveedor: solo fecha, moneda y datos del negocio. No comprueba cliente ni serie.
- BAI: vencimiento no anterior a hoy, régimen fiscal, NIF de cliente y negocio, exenciones, epígrafe IAE (persona física en Bizkaia), operación con no nacionales.
- BAI se calcula de dos formas: `isBAI()` por provincia y `businessIsBai()` por proveedor.

## BAI: Hacienda foral

- Envío síncrono en la petición. Cadena por negocio, no por serie.
- Estados: `PRESENTED` «Presentada»; `PRESENTED_WITH_ERRORS` «Presentada» con aviso; `REJECTED` «Rechazada»; `FAIL_TO_CONTACT` e `IN_PROGRESS` «Pendiente» (`gofre src/modules/Documents/BaiSubmission/components/Resume/DigitalStatusTag.tsx:22-30`).
- Con una anterior sin presentar, la nueva queda en `FAIL_TO_CONTACT` y la envía la cola.
- Avisos: uno por factura y usuario, más «otro usuario ha creado una factura» para el resto, salvo asesores (`libs/user-notifications/src/user-notifications.subscriber.ts:242-275`).

## Web

- `/documents?documentKind=DRAFT`: lo usan BAI, Navarra y los negocios sin Verifactu. Mezcla facturas, tickets y rectificativas.
- Dos vistas (tabla y revisión) con el mismo hook, `useDocumentBulkActions`: una acción nueva hay que cablearla en las dos. En Verifactu pasa igual (`VerifactuList.tsx` y `useVerifactuDocumentsReviewModeLayout.ts`).
- Emitir un borrador desde la edición no muestra la modal de Hacienda (`Update/hooks/useDocumentUpdate.ts:66-82`); solo sale al crear.
- Navarra no tiene hook propio: `isNavarraProvince(province)`.

## Tiempos

- 164 emisiones en producción (2026-12-15, 09–12 UTC): mediana 0,10 s; p95 1,4 s; máximo 4,9 s. Las de ~1 s serían las que se envían a Hacienda (inferencia).
