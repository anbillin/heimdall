---
area: bancos
version_leida: tortilla v5.161.1
ultima_revision: 2026-12-30
---

# Conexión bancaria e importación de movimientos

Leído en BO-18155 (importar) y BO-18272 y BO-18264 (conectar y archivar). La conciliación está sin leer a fondo.

- Importar: `POST /bank-transactions/load` (`modules/bank-transactions/src/entry-points/bank-transactions.controller.ts:58`), con `accountingAccountId` y `fromDate` en el cuerpo. Proveedor: el middleware bancario sobre Afterbanks (`modules/bank-transactions/src/infrastructure/providers/middleware-bank-transaction.provider.ts`). Conexiones: `modules/bank-connections`.
- Errores (`…/providers/map-middleware-transactions-http-error.ts:26-58`):
  - `longCode` 50002/50004/50005/50006/50008/50009 → `bank-two-factor-sms-required` (normal: el banco pide SMS, push o clave de su app, sobre todo para movimientos de más de 90 días).
  - El resto → `bank-transaction-provider-error`, **con el mensaje del proveedor tal cual** en `developerDescriptor` (llega al navegador).
- Línea base normal (diciembre de 2026): 10–75 cargas al día con 201 y menos de 10 respuestas 400, casi todas de doble factor.
- Los textos «Unexpected response from Afterbanks API», «servicekey» y «(V3)» no están en tortilla: vienen del middleware o del proveedor.

## Conectar, reconectar y archivar (BO-18272)

- Flujo de alta: `POST /bank-connections/widget-session` → el usuario pone sus claves en el widget → `GET /bank-connections/sync` → `POST /bank-connections/product` → la web lanza la importación. Billin no recibe las claves.
- `lastSync` se rellena ya al conectar (`set-bank-connection-product.use-case.ts:213-220`). La prueba de que una cuenta ha importado es `lastImportDate`.
- Cada paso por el widget genera una conexión con uuid nuevo. La cuenta sigue con la antigua y el producto sale «Conectada», sin poder elegirse.
- Una cuenta automática solo ofrece sincronizar, conciliar y archivar (`gofre/src/pages/payments/banks/BankDetailPage/BankDetailPage.tsx:156-183`).
- Archivar (`delete-single-accounting-account.use-case.ts:34-60`): desvincula conciliaciones, borrado lógico de la cuenta y desactivación en el proveedor, en ese orden. Los pagos siguen apuntando a la cuenta archivada.
- La web muestra el mismo aviso para todo error que no sea doble factor: el motivo real solo está en los logs.
- Cortes por tiempo: un 201 sin `contentLength` que dura 60 s justos es una petición cortada; el usuario ve un error. Ver [patrón](../patrones/importacion-bancaria-cortada-por-tiempo.md) (BO-18275).
- Bankinter empresas tarda normalmente 25–50 s en importar: es de los más expuestos al corte (BO-18275).

## «No puede conectar» frente a «no importa» (BO-18264)

- Mira hasta qué paso llega la sesión:
  - Solo `widget-session`: no salió de la ventana del proveedor. No hay conexión ni error en nuestros logs; hace falta la captura.
  - Hasta `product`: conectada. Si falla `load`, el motivo está en `developerDescriptor`.
- El usuario puede decir que «elige cuenta e importa» y estar todavía en la ventana del proveedor.
- La web solo atiende el código 200 de la ventana e ignora los errores (`gofre/…/BankAutomaticConnectionModal/hooks/useBankAutomaticConnectionWidgetMessages.ts:30-59`).
- Línea base: de las sesiones que abren la ventana, termina el 32–49 % (semanas del 26-10 al 23-11). Mínimo del 10 % la semana del 14-12 (BO-18155). No terminar es frecuente y no indica fallo por sí solo.
