---
area: shopify
version_leida: tortilla v5.161.1 (af8ba9487f)
ultima_revision: 2026-12-16
---

# Integración con Shopify (pedido → factura o ticket)

Leído en BO-17716. Rutas relativas a `repos/tortilla/apps/pantumaca/src/custom/shopify/`.

## Flujo

- Shopify llama a `POST /v1/integrations/shopify/webhooks/documents/<negocio>`. Lo atiende **pantumaca**, no tortilla-api (`shopify-documents.controller.ts`).
- Los reenvíos del mismo evento se descartan por `x-shopify-event-id`.
- Serie: la de la configuración de Shopify. Valores por defecto: los de factura del negocio (`invoice-business`), incluido `taxRegime`.
- Con Verifactu se crea un `Invoice`; en el resto, un `Document` con `source: shopify`. El número de pedido va en `reference` si la opción está activa.
- Si la validación falla, queda en borrador. En BAI también si el envío automático está desactivado.

## Líneas y productos

- Cada `line_item` se convierte en una línea con `name = title` y `description = name`, sin `productId` ni SKU (`maps/shopify-document.map.ts:538-541`, v5.161.1). Los pedidos de Shopify no descuentan stock (BO-18148).
- Hay clientes que conectan Shopify con conectores de terceros contra la API pública: sus documentos llevan `source: api`, no `shopify`, y no pasan por este flujo. Ver [api-linea-sin-productid-sin-stock](../patrones/api-linea-sin-productid-sin-stock.md).

## Factura o ticket (`maps/shopify-document.map.ts:313-371`)

- NIF = `billing_address.company`, el campo «Empresa» de **facturación** (`:414-417`). No se leen `shipping_address` ni `customer.default_address`. Hay un fix propuesto para leer también el envío (BO-17716); comprueba si ya está desplegado.
- Régimen `01`: factura si el campo trae cualquier texto, aunque no sea un NIF; ticket si está vacío.
- Otros regímenes: factura si es NIF de persona física, si el cliente es europeo no español, o si es español con formato de NIF.
- Sin `billing_address`: ticket.
- El contacto se crea **antes** de decidir (`mapContact`), así que cada ticket con dirección deja un contacto, normalmente sin NIF. El ticket no lo enlaza.

## De ticket a factura

- Acción «Emitir como factura» en la web: editor, ticket emitido y no anulado, sustituido ni corregido (`gofre src/modules/Documents/helpers/documentActionPermissions.ts:227`).
- El ticket pasa a `REPLACED`; la factura lleva `correctiveData.isReplacementFromReceipt: true`.

## Ruido en los logs

- `ValidationErrors` con mensaje `undefined` en cada pedido: el DTO rechaza campos no declarados (`forbidNonWhitelisted`, `libs/common/src/validation/validation-dto.ts`) y el controlador solo lo registra. No explica un fallo (inferencia: Shopify envía muchos más campos que el DTO).
