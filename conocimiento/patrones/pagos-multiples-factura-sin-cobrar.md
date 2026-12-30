---
patron: pagos-multiples-factura-sin-cobrar
area: pagos
estado: hipótesis
tickets: [BO-18031, BO-17915]
primera_vez: 2026-11-18
ultima_revision: 2026-12-16
version_analizada: tortilla v5.161.1 (código igual de v5.159.0 a v5.162.0)
---

# Pago conjunto: algunas facturas quedan sin cobrar y el reintento duplica pagos

## Síntoma (como lo cuenta el usuario)

- Selecciona varias facturas y registra el pago de todas a la vez. La aplicación confirma que se han actualizado.
- En el listado solo algunas aparecen como cobradas; en la pestaña de pagos están todos los pagos.
- Al repetir el pago con las que faltaban, los pagos de esas facturas aparecen duplicados.

## Señales para reconocerlo

En los datos:

- Documento con pagos vivos enlazados y `paidStatus: NOT_PAID` o `totalAmountFromPayments` menor que la suma de sus pagos.
- Varios pagos con el mismo `createdAt` al milisegundo (se crearon en la misma petición).
- Si ya hubo reintento, el estado puede haber quedado coherente: mira también los pagos borrados (ver `herramientas.md`).

En los logs:

- `POST /payments/multiple` con respuesta 201 y sin ningún `ERROR`.
- `[CreateMultiplePaymentsUseCase] save: Starting batch save - paymentCount: N` con N > 1.
- En `DOCUMENT_UPDATED` de las facturas afectadas, `logs.py` marca `!! NO ESCRITO en BBDD: hasCustomTotals, paidStatus, totalAmountFromPayments`, y `changes` solo trae `concepts` y `updatedAt`.
- Las facturas afectadas tienen `updatedAt` casi idéntico (1-2 ms).
- **Regla sin excepciones (3.167 eventos, 2026-11-25):** falla la factura que lleva `concepts` en `changes` y no es la primera del lote.
- El cliente suele encadenar lotes: mira la jornada entera y otros días, no solo las facturas del ticket.

## Causa

Comprobado en logs: la actualización de pago de algunos documentos no llega a la base de datos.

Mecanismo deducido del código de MikroORM 5.7.14 (sin reproducir): los pagos se guardan en paralelo sobre un único `EntityManager`. El primer `flush` incluye las demás facturas que cargaron con `concepts` como modificado. Mientras se ejecuta, los otros pagos cambian `paidStatus` en memoria, y al terminar el ORM da ese estado por guardado (`UnitOfWork.js:782-795`). Detalle del flujo en [sistema/pagos.md](../sistema/pagos.md).

El reintento duplica porque el filtro de "ya pagada" y el máximo permitido miran las columnas guardadas, no los pagos reales.

No es aleatorio: depende de qué facturas cargan con `concepts` como modificado. Les pasa a las que no se han tocado desde su creación (93 de 93) y a algunas editadas. El reintento siempre funciona porque `concepts` ya se reescribió. Sin determinar: por qué carga como modificado.

## Cómo confirmarlo en un ticket nuevo

1. Localiza los pagos del lote por `createdAt` idéntico y sus documentos.
2. `python3 scripts/logs.py --ids <documentos> --desde … --hasta …` en ±5 min de ese instante.
3. Si aparecen las señales de logs de arriba, es este patrón.

## Fix y corrección de datos

- Fix propuesto, no aplicado: guardado secuencial dentro de la transacción y, aparte, basar el filtro de "ya pagada" en la suma de pagos vivos. Prompt de implementación en `informes/BO-17915/prompt-implementacion.md` (sustituye al de BO-18031).
- Corrección de datos por documento afectado: `totalAmountFromPayments` = suma de pagos vivos; `paidStatus` según esa suma. No borrar pagos sin confirmarlo con el cliente. Siempre como propuesta.
- Si ya hubo reintento, la factura está bien y sobra un pago: se propone borrar el segundo. Borrar un pago no recalcula la factura.
- Alcance: general. El 2026-11-25, 189 escrituras perdidas de 3.167 (6 %), en 31 negocios.

## Historial

- 2026-12-16 · BO-17915 · segundo caso. Precisa el mecanismo y mide el alcance. 128 pagos duplicados vivos en ese negocio.
- 2026-12-16 · BO-18031 · primer diagnóstico. En ese caso no hizo falta corregir datos: el reintento dejó las facturas bien y el cliente borró los duplicados.
