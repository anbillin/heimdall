---
patron: shopify-ticket-sin-nif-en-facturacion
area: shopify
estado: confirmado
tickets: [BO-17716]
primera_vez: 2026-11-07
ultima_revision: 2026-12-16
version_analizada: tortilla v5.161.1, gofre v1.289.2
---

# Shopify genera tickets en vez de facturas porque falta el NIF en la dirección de facturación

## Síntoma (como lo cuenta el usuario)

- «Se crean tickets de caja en vez de facturas» con pedidos de Shopify, y asegura que los datos se introducen bien.
- Solo falla una parte de los pedidos.

## Señales para reconocerlo

En los datos:

- `search_entity documents {"owner", "source": "shopify", "receiptStatus": "IS_RECEIPT", "createdAt"}`: tickets con `contact: null`.
- Un contacto creado en el mismo instante con `vatNumber: null` y `vatNumberType: OTHER`.

En los logs (contenedor `pantumaca`, ver `herramientas.md`):

- El cuerpo de `POST …/webhooks/documents/<negocio>` trae `billing_address.company: null`. Mira también `shipping_address.company`: el NIF puede estar ahí, y por eso el comercio dice que está bien puesto.

Si `billing_address.company` trae un NIF y aun así sale ticket, **no es este patrón**: revisa el régimen fiscal por defecto (ver [sistema/shopify.md](../sistema/shopify.md)).

## Causa

Comprobado en código, datos y logs (51 de 51 tickets). La integración solo lee el NIF de `billing_address.company`; vacío → ticket.

## Qué hacer

- Fix propuesto, sin aplicar: si facturación viene vacía, usar el NIF de envío si es válido (decisión del 2026-12-16; prompt en `informes/BO-17716/prompt-implementacion.md`, fuera de git). Pendiente de decidir qué hacer si los nombres no coinciden.
- El fix no cubre los pedidos sin NIF en ningún campo (28 de 51 en BO-17716): dependen de la tienda.
- El comercio revisa el campo «Empresa» de su pantalla de pago y hace un pedido de prueba.
- Tickets ya emitidos: acción «Emitir como factura».

## Historial

- 2026-12-16 · BO-17716 · diagnosticado; fix propuesto en tortilla (pantumaca). Dos fases: NIF solo en envío (7-10 nov) y NIF ausente (desde el 24 nov). El motivo del cambio en la tienda queda como hipótesis.
