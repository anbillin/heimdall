---
patron: api-linea-sin-productid-sin-stock
area: stock
estado: confirmado
tickets: [BO-18148]
primera_vez: 2026-12-14
ultima_revision: 2026-12-17
version_analizada: tortilla v5.161.1 (af8ba9487)
---

# Documentos creados por la API pública con SKU pero sin `productId` no descuentan stock

No es un fallo de código: el contrato de la API funciona así. Se documenta porque el cliente lo reporta como fallo y el síntoma se confunde con el de [descripcion-linea-desvincula-producto-sin-stock](descripcion-linea-desvincula-producto-sin-stock.md).

## Síntoma (como lo cuenta el usuario)

- «Los pedidos de Shopify (o de otra tienda) no descuentan stock aunque el SKU es el mismo que en TS Facturas».
- Afecta a todos los documentos que llegan de la integración, no a algunas líneas.

## Señales para reconocerlo

En los datos:

- Documento con `source: api` (con la integración nativa de Shopify sería `source: shopify`). Suele llevar `reference` del tipo `SHOP-<n>` y el pedido en `comments`.
- Líneas con `productReference` y **sin `productId`** (ni `isDetachedFromProduct`). Para verlas todas: `search_entity documents {"owner": …, "source": "api"}` con `fields: [identifier, concepts]`.
- `search_entity products {"owner"}`: puede que ninguna `reference` coincida con los `productReference` de las líneas.

En los logs (`--contenedor pantumaca`): `DOCUMENT_CREATED` sin `PRODUCT_STOCK_UPDATE` del mismo documento.

## Causa

- El DTO de línea de la API pública acepta `productId` y `productReference` como campos independientes (`apps/shared/documents/dtos/line/document-line-base.dto.ts:173-191`), y el transformador los copia sin buscar el producto por referencia (`apps/shared/documents/transforms/document-line-dto-to-entity.ts:25-26`).
- El stock solo cuenta las líneas con `productId` (`libs/documents/src/document-effects/products.service.ts:136-147`).

## Qué hacer

- Cliente: el conector debe enviar `productId` en cada línea (los obtiene con `GET` de productos en la API pública, `apps/pantumaca/src/products/product-list-preview.controller.ts:27`) y ajustar a mano el stock ya vendido.
- Producto (sin decidir): resolver `productReference` → producto cuando no llega `productId`. Riesgo: referencias repetidas en el catálogo.
- La integración nativa de Shopify tampoco enlaza productos ([sistema/shopify.md](../sistema/shopify.md)): no es una alternativa para el stock.

## Historial

- 2026-12-17 · BO-18148 · diagnosticado con datos (28 tickets de API, ninguno con `productId`; ninguna referencia del catálogo coincide) y logs. Sin fix de código.
