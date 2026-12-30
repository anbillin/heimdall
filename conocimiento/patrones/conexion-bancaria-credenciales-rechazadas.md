---
patron: conexion-bancaria-credenciales-rechazadas
area: bancos
estado: confirmado
tickets: [BO-18272]
primera_vez: 2026-12-29
ultima_revision: 2026-12-29
version_analizada: tortilla v5.161.1, gofre v1.289.2
---

# Una cuenta conectada deja de importar: el banco rechaza las credenciales guardadas

## Síntoma (como lo cuenta el usuario)

- «Error al sincronizar los movimientos bancarios» en una sola cuenta, siempre, con cualquier fecha.

## Señales para reconocerlo

- `POST /bank-transactions/load [400]` con `bank-transaction-provider-error` y `Credenciales incorrectas`, en 1–2 s.
- Otras cuentas del mismo banco importan bien: `search_entity accounting-accounts {"bankName","lastSync":{"$gte"}}`. Si fallan muchas, es [proveedor-bancario-caido](proveedor-bancario-caido.md).
- `lastImportDate: null` significa que nunca ha importado, aunque `lastSync` tenga fecha.

## Causa

Externa: las claves guardadas en el proveedor ya no valen (el motivo exacto no se ve). Dos carencias del producto lo agravan:

- El aviso es el mismo para cualquier error (`SyncBankTransactionsModal.tsx:126`).
- No se puede reconectar una cuenta automática. Al conectar de nuevo, el producto sale «Conectada» y deshabilitado (`apply-billin-product-status-to-middleware-products.ts:34-44`, `BankConnectionProductListItem.tsx:24,36`).

## Qué hacer

Archivar la cuenta y conectarla de nuevo. Avisar antes: no se deshace, se crea una cuenta nueva, se pierden las conciliaciones y los pagos siguen en la archivada. Contar antes `bank-transactions` y `payments` de la cuenta para decirle qué le afecta.

Mejora pendiente de Producto: código de error propio y reconexión sobre la misma cuenta (`updateMiddlewareIdentifiers` existe y no se usa).

## Historial

- 2026-12-29: BO-18272 (`bbva_emp`). Solución vista en otro cliente con el mismo error: archivó, reconectó e importó 532 movimientos en 5 minutos. En el cliente del ticket está pendiente. Del 18 al 29-12, 4 de 166 cuentas con credenciales o datos incorrectos.
