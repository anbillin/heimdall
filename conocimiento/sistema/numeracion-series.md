---
area: numeracion-series
version_leida: tortilla v5.161.1
ultima_revision: 2026-12-21
---

# Numeración de series (documentos legacy)

Leído en BO-18195. Para Verifactu (`Invoice`), ver [emision-verifactu](emision-verifactu.md) («Numeración»).

- `DocumentSerie`: `serialCode`, `lastNumber`, `initialNumber`, `targetDocument` (`INVOICE`, `EXPENSE`, `QUOTE`, `PROFORMA_INVOICE`, `DELIVERY_NOTE`, `TEST_INVOICE`…). Se consulta con `search_entity document-series {owner}`.
- **El número se asigna al guardar.** Al crear un documento que no es borrador, `createDocument` pone `serie.lastNumber = max(lastNumber, document.code)`; los borradores se guardan con `code = 0` (`libs/documents/src/document-mutation/document-mutation.service.ts:69-76`, `:313-315`).
- **El formulario muestra el siguiente número calculado**: `getDocumentSeriesMap` devuelve `lastNumber = pickUpNextSerialNumber - 1`. En un negocio con Verifactu, o que haya firmado Verifactu, mira también la tabla `invoice` (`libs/document-series/src/services/document-series.service.ts:362-383`, `pickUpNextSerialNumber` en `:252`).
- Por eso, abrir una factura y no emitirla no consume número, y la siguiente vuelve a mostrar el mismo.
- Comprobar que la serie no tiene huecos: `count` de documentos de la serie (con `includeDeleted`) = `lastNumber - initialNumber + 1`.
- Documentos legacy: la fecha de emisión (`issuedDate`) la elige el usuario y puede ser anterior a `createdAt`. El listado filtra por `issuedDate`.
- **Hipótesis** (sin comprobar): el `code` lo envía el cliente. Con dos pestañas abiertas podrían emitirse dos facturas con el mismo número; hay que ver si existe un índice único que lo impida.
