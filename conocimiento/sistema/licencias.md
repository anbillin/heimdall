---
area: licencias
version_leida: tortilla v5.161.1, gofre (versión desplegada)
ultima_revision: 2026-12-21
---

# Licencias de gestoría (license packs)

Leído en BO-18194 y BO-18156.

## Modelo

- `LicensePack` (`libs/entities/src/license-pack/models/license-pack.entity.ts`): `owner` (el negocio de la gestoría, `type: bookkeeping`), `subscriptionProduct` (p. ej. `plan_unlimited_external`, `duration P01Y`, `kind external`), `totalLicenses`, `availableLicenses` (contador, **no se recalcula** con las suscripciones), `acquiredAt`, `renewingAt`, `autoRenew` (`true` solo si se compró online con Stripe) y `orderNumber` (`LIC<año><n>`).
- Cada cliente con licencia tiene una `Subscription` con `provider: external`, `licensePack`, `partner` (p. ej. `contasol`, `goldensoft`), `endDate` y `preLicenseEndDate` (el fin que tenía antes de la licencia vigente).
- Fin del pack = (`renewingAt` ?? `acquiredAt`) + `duration`, más `AUTO_RENEW_GRACE_DAYS` si `autoRenew` (`libs/license-packs/src/domain/services/compute-pack-end-date.ts`).

## Flujos

- **Asignar desde la web** (`POST /license-packs`, `apps/tortilla-api/src/license-packs/license-packs.controller.ts:89-104`): elige **el pack vigente que caduca antes**, sin margen mínimo (`select-soonest-expiring-assignable-pack.ts:19,48-62`). La licencia vence cuando vence el pack (`license-packs-assignment.service.ts:123-124`). Un pack al que le quedan horas sirve.
- **API pública del partner** (pantumaca, scopes `api-trusted*`): `POST /v1/license-packs` crea packs a nombre de la gestoría; `POST /v1/license-packs/:pack/subscription/:sub` asigna (400 `subscription-plan-change-not-allowed` / `same-plan` si ya tiene ese plan); `PUT /v1/subscriptions/:id` acepta un `endDate` en el pasado. En los logs se ve el agente `Make/production`.
- **Liberación diaria**: cron `45 0 * * *`, contenedores `tortilla-consumer-*`. Selecciona `provider external`, con `licensePack` y `endDate <= now` (`list-expired-license-subscriptions.use-case.ts:37-41`) y libera cada una (`release-expired-license.use-case.ts`). Deja la suscripción como `trial` con `endDate` = el fin de la licencia y `licensePack: null`. **Mira la fecha de la suscripción, no la del pack.** Logs: `[ExpiredLicenseReleaseConsumerService]: Queued N…` y `[ReleaseExpiredLicenseUseCase]: Released … subscription <id> from pack <id>`.
- **Renovación** (`license-pack-renewal.service.ts:26,35`): `renewingAt` = fin del periodo anterior, y alarga las suscripciones `external` hasta el nuevo fin. Solo la llama `modules/license-purchases` (Stripe). Los packs `external` no se renuevan solos: el partner compra packs nuevos.

## Panel (gofre)

- `GET /license-packs/summary` (`retrieve-license-pack-summary.use-case.ts:28-39`): `totalLicenses` y `assignedLicenses` suman **todos** los packs, caducados incluidos. `availableLicenses` da 0 para los caducados. Por eso, con un pack caducado, «compradas» ≠ «asignadas + disponibles».
- gofre: `src/modules/Bookkeeper/Licenses/components/LicensesSummarySection.tsx:101-127` y `src/modules/Bookkeeper/Home/components/HomeSummaryCards/LicensesCard.tsx:69-81`.

## Consultas

- Packs de una gestoría: `search_entity license-packs {"owner": {"users": {"user": {"email": <gestor>}}}}` (funciona; 2026-12-21).
- Clientes de un pack: `find_subscriptions {licensePack, includeDeleted: true}`. Clientes de todos los packs: `search_entity subscriptions {"licensePack": {"owner": <gestoría>}}` con `fields`, pero la respuesta trae los negocios cliente completos (con datos personales): no copies nada.
- `find_business {userEmail: <gestor>}` devuelve los **negocios cliente** de la gestoría. El negocio de la gestoría se encuentra por `fiscalName`, o por el `owner` de sus packs.

## Compra y renovación online (Stripe, `modules/license-purchases`) (leído en v5.161.1, 2026-12-22, BO-18209)

- Los eventos de Stripe con metadatos de compra de licencias se desvían a `STRIPE_LICENSE_PURCHASE_EVENT` (`stripe-hooks.service.ts:240-282`). Los aplica `HandleLicensePurchaseStripeEventUseCase` (la tabla de transiciones está en su cabecera, `handle-license-purchase-stripe-event.use-case.ts:51-93`).
- Renovación: `invoice.paid` `subscription_cycle` crea una línea nueva y renueva el pack. `invoice.payment_failed` crea una línea pendiente y envía «No hemos podido renovar tus licencias» (`:223-232`, `:411-416`). Si Stripe termina la suscripción, la línea pendiente falla.
- La **factura de Billin** de la renovación no la emite este módulo, sino My Expenses al llegar `invoice.finalized`, antes del cobro (ver [suscripciones](suscripciones.md), «Factura de Billin…»). Por eso, con la tarjeta rechazada, llegan a la vez el aviso de impago y la factura (BO-18209).
