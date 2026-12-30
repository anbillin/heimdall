---
patron: licencia-liberada-antes-que-su-pack
area: licencias
estado: confirmado
tickets: [BO-18194, BO-18156]
primera_vez: 2026-12-21
ultima_revision: 2026-12-21
version_analizada: tortilla v5.161.1
---

# A los clientes de una gestoría se les «desasigna sola» la licencia; el panel muestra más «compradas» de las pagadas

## Síntoma (como lo cuenta el usuario)

- «Mi cliente no puede entrar: tiene la licencia desasignada. La reasigno y al rato vuelve a estar desasignada».
- «Compré 10 y el panel dice 17 compradas, 7 asignadas, 0 disponibles».

## Señales para reconocerlo

En los datos:

- Pack con `acquiredAt` de hace justo un año, `autoRenew false`, sin `renewingAt` (caducado) y todas sus licencias disponibles.
- Varios packs de 1 licencia creados en la misma mañana: compras automáticas del partner.
- Suscripciones con `preLicenseEndDate` a las 00:00 del día de la caducidad, o con fechas de fin propias que no coinciden con las de su pack.
- Contador del pack (`totalLicenses − availableLicenses`) distinto del número de suscripciones que lo apuntan.

En los logs (`gcloud` en `container_name=~"tortilla"` y `"pantumaca"`; `logs.py` no lee los consumidores):

- 00:45 UTC: `[ReleaseExpiredLicenseUseCase]: Released … from pack <id>`.
- Reasignación desde la web con `SUBSCRIPTION_UPDATED {endDate: <hoy a la hora de compra del pack>}`.
- `pantumaca`: `POST /v1/license-packs/…/subscription/…` [400] `same-plan`, y a continuación `PUT /v1/subscriptions/…` [200] `{"endDate": <ayer>}` con `userAgent "Make/production"`.

## Causa

1. La liberación diaria mira la fecha de fin de la suscripción, no la del pack (`list-expired-license-subscriptions.use-case.ts:37-41`). Una fecha de fin anterior a la del pack (a las 00:00, o editada a mano) libera la licencia antes de tiempo.
2. Al asignar desde la web se elige el pack que caduca antes, aunque le queden horas (`select-soonest-expiring-assignable-pack.ts:19`).
3. La automatización del partner, si la asignación falla, pone la fecha de fin en el día anterior. La API lo acepta.
4. El resumen cuenta los packs caducados en «compradas» (`retrieve-license-pack-summary.use-case.ts:34-38`).

## Qué hacer

- Comprobar que los clientes tienen hoy una licencia con fin futuro (`find_subscriptions {licensePack}`).
- Avisar al responsable de la integración del partner del `PUT` con fecha pasada.
- Fixes propuestos (pendientes de decisión de Producto): ver `informes/BO-18194/informe.md` y `prompt-implementacion.md`.

## Historial

- 2026-12-21: BO-18194 (pack de 10 caducado el 17-12; 61 licencias liberadas ese día en todo el sistema) y BO-18156 (fechas por cliente editadas a mano, contador desajustado; una licencia caduca el 30-12 aunque su pack siga vigente).
