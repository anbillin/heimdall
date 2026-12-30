# Stock de productos

Leído en tortilla v5.161.1 y gofre v1.289.2 (2026-12-16). Comprueba las líneas antes de citarlas.

## Entidades y campos

- `products`: `availableStock`, `alarmStockThreshold`, `description` (la «Información adicional del producto»), `sellingPrice`, `taxKey`. `availableStock` puede ser negativo.
- Stock activado por negocio: valores por defecto de producto, `data.stockEnabled` (tortilla `products.service.ts:121-126`; gofre `productsDefaultValues()?.stockEnabled`, `Concept.tsx:401-402`).
- Línea de documento legacy (`documents.concepts[]`): `productId`, `productReference`, `quantity`, `description` («Información adicional» en pantalla), `isDetachedFromProduct`.

## Cuándo se mueve el stock

tortilla `libs/documents/src/document-effects/products.service.ts`:

- Alta (`:35-66`), edición (`:68-93`, solo la diferencia de `quantity` por `productId`) y borrado/anulación (`:95-115`) publican `PRODUCT_STOCK_UPDATE` con `products: [{id, quantity}]`. Lo aplica `libs/products/src/suscribers/update-stock.subscriber.ts` (no leído en detalle).
- No se emite si: no hay líneas con producto, el documento es `DRAFT`, es presupuesto, proforma o **albarán** (`:150-158`), o el stock no está activado (`:117-134`).
- Rectificativas: cantidad en negativo (`:57`) y no se filtran las líneas desvinculadas (`:142-145`).
- Facturas Verifactu: `modules/products/src/infrastructure/adapters/invoice-product.service.ts` mapea las líneas a `Concept` y llama al mismo servicio; no copia `isDetachedFromProduct` (`:69-93`). Sin comprobar cómo se desvincula una línea Verifactu.
- **API pública** (BO-18148, tortilla v5.161.1): la línea solo se enlaza al producto si llega `productId`. `productReference` se guarda como texto y no se busca el producto (`apps/shared/documents/dtos/line/document-line-base.dto.ts:173-191`, `apps/shared/documents/transforms/document-line-dto-to-entity.ts:25-26`). Sin `productId` no hay stock. Patrón: [api-linea-sin-productid-sin-stock](../patrones/api-linea-sin-productid-sin-stock.md).
- **Integración nativa de Shopify**: las líneas no llevan `productId` ni SKU (`apps/pantumaca/src/custom/shopify/maps/shopify-document.map.ts:538-541`), así que tampoco mueven stock.
- Facturar desde albaranes: el albarán no descuenta; lo hace la factura que agrupa sus líneas (`groupName: "ALBARÁN …"`).

## Desvinculación de producto (`isDetachedFromProduct`)

- La decide **gofre** al enviar: `processConcepts.ts:60, 108-114` → `conceptWithProductHasChanged` (`:159-177`), que compara nombre, descripción, `taxKey` y precio unitario con `productValues`. Cantidad, descuento y unidad de medida no cuentan. Una vez guardada a `true`, se conserva al reeditar.
- Antes de emitir, el modal «Modificación en producto» (`Form.tsx:289-293`, `ReceiptForm.tsx:151`) avisa si alguna línea va a desvincularse. No menciona el stock.
- En backend: `document-detach-product.subscriber.ts` marca desvinculadas las líneas cuando se borra el producto (`PRODUCT_DELETE_MULTIPLE`).
- Una línea desvinculada no descuenta stock, ni cuenta en ventas del producto (`modules/product-sales/.../document-sales.fragments.ts:84`) ni en «producto usado» (`product-is-used.use-case.ts:24`).

## Qué muestra la pantalla

- El aviso de stock de la línea (`StockWarnings`) solo sale si la línea tiene producto, cantidad, stock activado y no está desvinculada (`Concept.tsx:403-412`).
