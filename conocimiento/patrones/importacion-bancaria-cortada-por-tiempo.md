---
patron: importacion-bancaria-cortada-por-tiempo
area: bancos
estado: confirmado
tickets: [BO-18275]
primera_vez: 2026-11-19
ultima_revision: 2026-12-30
version_analizada: tortilla v5.161.1, gofre v1.289.2
---

# La importación bancaria se corta antes de que responda el proveedor

## Síntoma (como lo cuenta el usuario)

- «Error al sincronizar los movimientos bancarios» a ratos, con cuentas que otras veces importan bien.

## Señales para reconocerlo

- `POST /bank-transactions/load [201]` **sin `contentLength` ni sesión** y con duración clavada: 60 s (o 15 s entre el 19-11 y el 02-12-2026). El 201 engaña: la respuesta no se envió.
- El resultado real llega después, en `getTransactions ←` (bien) o `getTransactions — HTTP 422` (error). Míralo siempre: el corte puede tapar un fallo del banco.
- Al repetir enseguida: `A call with the same parameters is running`.

## Causa

La importación es una sola petición que espera al proveedor, y algo delante de tortilla la corta. Hipótesis: el límite de nginx o del gateway; la configuración de producción no está en el repo.

## Qué hacer

- Si el proveedor acabó respondiendo bien: comprobar si los movimientos ya están antes de repetir.
- Si respondió con error: esperar y repetir. Para escalar, dar los `debugId`.
- No archivar ni reconectar la cuenta.

Mejora pendiente de decisión: ampliar el límite, o importar en segundo plano.

## Historial

- 2026-12-30: BO-18275 (`bankinter_emp`). Cuatro cortes de 60 s el 29-12 que tapaban un `longCode` 1000 del banco. 383 cortes de 15 s entre el 19-11 y el 02-12, en todos los clientes. Línea base: 1–27 cortes de 60 s por semana.
