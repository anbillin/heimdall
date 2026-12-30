---
patron: proveedor-bancario-caido
area: bancos
estado: confirmado
tickets: [BO-18155]
primera_vez: 2026-12-21
ultima_revision: 2026-12-21
version_analizada: tortilla v5.161.1
---

# Varios clientes no pueden importar movimientos del banco a la vez, con bancos distintos

No es un fallo de tortilla: es una incidencia del proveedor de agregación (Afterbanks).

## Síntoma (como lo cuenta el usuario)

- «No puedo conectar con el banco» o «no me trae los movimientos de ayer», en varios tickets el mismo día y con varios bancos.

## Señales para reconocerlo

En los logs (`tortilla`), `POST /bank-transactions/load [400]` con `bank-transaction-provider-error` muy por encima de la línea base (menos de 10 al día), y en muchas cuentas distintas. Mensajes vistos: `Token expired or does not exist`, `… is an invalid servicekey.`, `No se han encontrado productos (V3)`, `Unexpected response from Afterbanks API: 202`, `Error inesperado en el servidor`. Los `bank-two-factor-sms-required` son normales y no cuentan.

Recetario: un `gcloud logging read … textPayload:"POST /bank-transactions/load"` por día (límite 5000), y agrupar por estado, `developerDescriptor` y `accountingAccountId`.

## Causa

Externa. tortilla traduce el error a un 400 controlado (`map-middleware-transactions-http-error.ts:55-58`), pero reenvía el mensaje literal del proveedor. En BO-18155 ese mensaje incluía una servicekey.

## Qué hacer

- Comprobar si el pico sigue. Si sigue, escalar al equipo de bancos para que abra un ticket con el proveedor.
- Cuando termine, pedir a los clientes que vuelvan a importar: se traen también los días del fallo.
- Si el mensaje del proveedor trae credenciales, avisar para rotarlas y **no copiarlas** en informes.

## Historial

- 2026-12-21: BO-18155. Pico del 14 al 17-12 (máximo de 211 respuestas 400 en 42 cuentas el 15-12). Normal desde el 18-12.
