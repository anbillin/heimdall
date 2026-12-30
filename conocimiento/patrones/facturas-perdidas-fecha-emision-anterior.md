---
patron: facturas-perdidas-fecha-emision-anterior
area: documentos
estado: confirmado
tickets: [BO-18195]
primera_vez: 2026-12-21
ultima_revision: 2026-12-21
version_analizada: tortilla v5.161.1
---

# «Emito facturas y no se guardan»: facturas con fecha de emisión anterior al día en que se crearon

No es un fallo de código. Se documenta porque el cliente lo reporta como pérdida de facturas.

## Síntoma (como lo cuenta el usuario)

- «Hice muchísimas facturas el día X y en el programa solo aparecen unas pocas».
- «Al hacer la siguiente factura me coge el número de la que ya había emitido».

## Señales para reconocerlo

En los datos:

- La serie no tiene huecos: el `count` de `find_documents {businessId, serialCode, includeDeleted: true}` es igual a `lastNumber - initialNumber + 1` en `search_entity document-series {owner}`.
- No hay borradores (`find_documents {businessId, status: DRAFT}` → 0).
- Las facturas creadas el día X (`find_documents {createdFrom, createdTo}`) tienen `issuedDate` de días anteriores: el cliente factura en lote y con fechas atrasadas. El listado filtra por `issuedDate`, así que no las muestra en el día X.
- Solo pasa en negocios sin Verifactu (documentos legacy). En Verifactu la fecha de emisión es la del día.

En los logs (si aún existen): `POST /documents [201]` + `DOCUMENT_CREATED` en cada factura, sin respuestas ≥400.

## Causa

- El número se asigna al guardar la factura, no al abrir el formulario (`libs/documents/src/document-mutation/document-mutation.service.ts:69-76,313-315`). El formulario muestra `lastNumber + 1` (`libs/document-series/src/services/document-series.service.ts:362-383`). Si se abre una factura y no se emite, la siguiente muestra el mismo número.

## Qué hacer

- SAT: enseñar al cliente la diferencia entre el día en que creó las facturas y la fecha de emisión. Darle el rango de números que creó ese día.
- Si insiste en que falta una factura concreta: pedir la hora exacta y revisar los logs mientras se conservan (menos de unos 6 meses, ver [herramientas](../herramientas.md)).

## Historial

- 2026-12-21: BO-18195. 48 facturas creadas el 28-02-2026 con fechas del 22 al 27; el listado del 26 al 28 mostraba 15. Serie sin huecos (4715/4715). Logs de febrero ya no disponibles.
