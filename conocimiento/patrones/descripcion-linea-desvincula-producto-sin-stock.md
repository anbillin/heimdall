---
patron: descripcion-linea-desvincula-producto-sin-stock
area: stock
estado: confirmado
tickets: [BO-17977]
primera_vez: 2026-12-01
ultima_revision: 2026-12-16
version_analizada: gofre v1.289.2 (igual en development f6f61583), tortilla v5.161.1
---

# «Información adicional» en una línea desvincula el producto y no descuenta stock

## Síntoma (como lo cuenta el usuario)

- Emite una factura con productos y algunas líneas no descuentan stock.
- Las que no descuentan llevan texto en «Información adicional» (fechas, nombre de alumno, referencia…).
- Antes de emitir vio (o no recuerda) el aviso «Modificación en producto».

## Señales para reconocerlo

En los datos (`find_documents` con `fields: [identifier, concepts]`):

- Líneas con `productId` y `isDetachedFromProduct: true` cuyo nombre, `unitPrice` y `taxKey` coinciden con el producto (`get_entity products <id>`) y solo difiere `description`.
- En el mismo documento, líneas con `description: ""` sin `isDetachedFromProduct`.

En los logs:

- `EVENTO PRODUCT_STOCK_UPDATE` justo antes de `DOCUMENT_CREATED`. `logs.py` no muestra su carga: hay que leer `products` de esa entrada (ver `herramientas.md`). Las líneas desvinculadas no aparecen.

## Causa

Comprobado en código, datos y logs. gofre decide la desvinculación al enviar el formulario: `conceptWithProductHasChanged` compara nombre, **descripción**, `taxKey` y precio (`gofre src/modules/Documents/helpers/processConcepts.ts:159-177`). tortilla excluye del stock las líneas desvinculadas salvo en rectificativas (`libs/documents/src/document-effects/products.service.ts:136-148`). Detalle en [sistema/stock.md](../sistema/stock.md).

La comparación de la descripción ya estaba en el commit inicial de gofre (2024-12-19): no es una regresión. Un comentario de Jira afirma que la información adicional no debe desvincular: **pendiente de que Producto confirme el comportamiento esperado**.

## Qué hacer

- Fix propuesto: quitar la descripción de la comparación (prompt en `informes/BO-17977/prompt-implementacion.md`, fuera de git).
- Datos: no se corrigen. El cliente ajusta el stock a mano desde la ficha del producto. Cambiar `isDetachedFromProduct` en documentos emitidos no recalcula el stock.

## Historial

- 2026-12-16 · BO-17977 · diagnosticado y confirmado con datos y la carga de `PRODUCT_STOCK_UPDATE`. Fix propuesto en gofre, sin aplicar.
