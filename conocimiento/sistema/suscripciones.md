# Suscripciones, assets y permisos del plan (Stripe)

Leído en tortilla v5.161.1 y gofre v1.289.2 (2026-12-18). Comprueba las líneas antes de citarlas.

## Entidades y cómo se relacionan

- `subscriptions` (consulta por `business`): una por negocio. Campos clave: `provider` (`stripe`, `trial`, `external`), `providerId` (`sub_…` de Stripe), `startDate`, `endDate`, `nextPaymentDate` y `products` (uno: el plan).
- `subscription-products`: catálogo. `productId` (`plan_pro_monthly`…), `duration` (`P01M`/`P01Y`), `gracePeriodDays` (14 en los planes) y `scopes` (permisos con sus límites, p. ej. `ocr::scan` `monthlyMax`).
- `assets` (`find_assets`): lo que el negocio puede usar ahora. Uno por producto de la suscripción, con `startDate`, `endDate` y `active`. Se **borran y recrean** en cada `afterUpdate` de la suscripción (`libs/subscriptions/src/subscription-effects/subscription-effects.service.ts:26-34`).
- `stripe_price` (no expuesta en `gofrera-mcp`): traduce un precio de Stripe a un `subscription_product`. Si falta un precio, la renovación de Stripe falla (patrón [stripe-precio-antiguo-renovacion-plan-caduca](../patrones/stripe-precio-antiguo-renovacion-plan-caduca.md)).

## Campos que deben cuadrar

- `price` de la suscripción = `price` de catálogo de su producto (salvo precios antiguos del reprecio aún vigentes: Pro 15/150, Ilimitado 24/240). Si no cuadra con el de otro plan, el pago no aplicó el producto.

- Asset de Stripe: `endDate = nextPaymentDate + gracePeriodDays` (`subscription-effects.service.ts:84-88`). Trial: `endDate` de la suscripción o `startDate + duration + gracia`. External: `endDate` de la suscripción.
- Suscripción Stripe activa: `nextPaymentDate` en el futuro. Si está en el pasado y no hay impago, la renovación no se registró.
- La duración del producto local debería coincidir con el intervalo del precio de Stripe. Se ha visto un producto «anual» cobrado como mensual (BO-18149).

## De dónde salen los permisos del token

- `calculateScopes` (`libs/assets/src/assets/assets.service.ts:38-60`): suscripciones y assets con `startDate <= now` y `endDate >= now` o `null`. Un asset vencido quita **todos** los permisos de su producto.
- `ocr::scan`: gofre solo llama a `/ocr/remaining` si el token lo trae (`gofre/src/modules/Documents/Upload/hooks/useGetRemainingScans.tsx`) y oculta el contador si no hay datos (`UpgradeText.tsx`). La API responde 404 sin ese permiso (`apps/tortilla-api/src/ocr/ocr/controller/ocr.controller.ts:72-74`).
- Cupo de OCR: `monthlyMax` menos los `ocr_scan` del periodo mensual anclado al día de `startDate` de la suscripción (`libs/asset-checker/src/checkers/checker-ocr-scan.service.ts`). En trial no cuenta lo consumido salvo con `validateCurrentState`.

## Webhooks de Stripe (`POST /stripe/hooks`, `libs/stripe/src/webhooks/stripe-hooks.service.ts`)

- En cada renovación llegan, en este orden:
  1. `customer.subscription.updated` → `afterSubscriptionUpdated` (`stripe-subscriptions-effects.service.ts:338`): guarda `endDate`/`requestedCancellationAt` (recrea los assets) y reconcilia precio/producto. Solo guarda `current_period_end` si cambia el precio o el producto.
  2. Una hora después aprox., `invoice.paid` (`billing_reason: subscription_cycle`) → `afterSubscriptionPaid` → `updatePaidSubscription`: `nextPaymentDate = line.period.start + product.duration` y recrea los assets.
- Las peticiones de Stripe llevan `[sessionId]: partner-…`, y su URL no lleva uuid: se encuentran por `sub_…`, `in_…` o `evt_…`.
- Stripe reintenta un webhook que devuelve 500 (minutos, horas y días) y al final se rinde, sin dead-letter.
- Los eventos que llevan metadatos de compra de licencias se desvían antes del `switch` (`divertLicensePurchaseEvent`).
- `invoice.paid` con `StripeSubscription` local ya existente (`afterSubscriptionPaid`, `stripe-subscriptions-effects.service.ts:56-130`): primero `syncActiveStripeSubscription` (`:618-650`) re-apunta `stripeSubscriptionId` a la suscripción activa en Stripe si no coincide (log `Syncing subscription for business …`); después `updatePaidSubscription` escribe `price`, `providerId`, `nextPaymentDate` y limpia `endDate`. **No cambia el producto** ni `stripePrices`: si el precio pagado es de otro plan, el producto local queda desfasado (patrón [stripe-pago-no-aplica-producto](../patrones/stripe-pago-no-aplica-producto.md)). Leído en v5.161.1 (2026-12-21).
- El producto solo se cambia en el alta (`stripe-subscriptions-reactive.service.ts:64`) y en `changeProductSubscription` (`:245`), al que se llega desde `customer.subscription.updated` cuando `getNewPrices` (`stripe-subscriptions-effects.service.ts:489-502`) ve un precio que no está en `StripeSubscription.stripePrices`.
- `customer.subscription.created` no se trata. `customer.subscription.deleted` (`afterSubscriptionCancelled`, `:283-307`) busca el `StripeSubscription` por id de Stripe: si ya se re-apuntó a otra suscripción, no hace nada; si no, cancela la suscripción local.
- Precio de Stripe → producto: los ids nuevos del reprecio están en `apps/brunch/src/subscriptions/migrate-stripe-subscription-prices.constants.ts` (producción, `old`/`new` por plan); p. ej. `price_1Tq9ui…` = Pro mensual 17 €.

## Reprecio de 2026 (BO-15495 / BO-15634)

- Precios nuevos: Pro 17 €/mes y 168 €/año; Ilimitado 28 €/mes y 276 €/año. Los antiguos: Pro 15 y 150, Ilimitado 24 y 240.
- Las suscripciones se migran en Stripe con el script de brunch `stripe:repricing-migrate-subscriptions` (`apps/brunch/src/subscriptions/migrate-stripe-subscription-prices.service.ts`), por ventanas de renovación y con `--dry-run`.
- La tabla `stripe_price` se actualizó con un SQL manual que sustituye el id antiguo por el nuevo. Es inferencia, no comprobado contra la tabla.

## Backoffice

- `apps/shared/admin/admin/admin.controller.ts:376` y `:443` llaman a `afterUpdate`: cambiar la suscripción desde backoffice regenera los assets.

## Qué regenera los assets y qué no (leído en v5.161.1, 2026-12-22, BO-18226)

- El asset es una copia derivada: solo se recalcula en `afterUpdate` (`libs/subscriptions/src/subscription-effects/subscription-effects.service.ts:26-36`).
- **Sí lo regeneran:** los webhooks de Stripe que pasan por `StripeSubscriptionsHelper.updateSubscription` (`libs/stripe/src/subscriptions/stripe-subscriptions-helper.service.ts:47-56`) y `PUT /admin/subscriptions/:id` (`admin.controller.ts:401-445`), aunque se guarde sin cambios.
- **No lo regeneran:** editar el asset con el `PUT /admin/:entity/:id` genérico (`admin.controller.ts:1177-1193`), ni cambiar la suscripción por SQL. Además, la siguiente regeneración sobrescribe a mano lo que se haya puesto en el asset.
- `afterSubscriptionUpdated` regenera los assets **antes** de reconciliar el precio (`stripe-subscriptions-effects.service.ts:373-382`). Si producto y precio ya cuadran, `reconcileSubscriptionFromRemotePrice` sale sin escribir (`stripe-subscriptions-reactive.service.ts:197-199`) y descarta el `current_period_end` de Stripe. Solo `syncSubscriptionToStripePrice` (cambio de precio o producto) guarda `nextPaymentDate: periodEnd` (`:238`).
- `updatedAt` sirve de auditoría: cualquier escritura por el ORM lo cambia (`libs/entities/src/base.entity.ts:48-51`) y emite `SUBSCRIPTION_UPDATED` con `changes`. Si un campo cambió y `updatedAt` no, se escribió fuera de la aplicación (SQL).
- Los permisos se calculan al emitir el token (`libs/auth/src/auth.service.ts:511-517` → `assets.service.ts:38-70`). Un `login-token` nuevo con 403 `… not available` confirma que no hay asset vigente en ese momento.

## Factura de Billin de cada cobro de Stripe (My Expenses) (leído en v5.161.1, 2026-12-22, BO-18209)

- Con `MY_EXPENSES_INVOICING_ENABLED=true`, Billin emite su propia factura desde el negocio My Expenses (`source: stripe`, `reference` = número de la factura de Stripe, serie `F<año>`) y la envía por correo en el mismo paso (`modules/my-expenses-invoicing/src/application/use-cases/create-my-expenses-invoice.use-case.ts:81-98`). Las licencias usan la plantilla `SEND_LICENSE_PURCHASE_INVOICE`.
- **Qué webhook emite cada una** (`libs/stripe/src/webhooks/stripe-hooks.service.ts`):
  - `invoice.paid` → solo `subscription_create` (`:106` planes, `:356` licencias).
  - `invoice.finalized` → `subscription_cycle`, upgrade, downgrade (rectificativa) y pago único (`:368-385`), **sin comprobar el pago**. Stripe finaliza una renovación ~1 h después de crearla y la cobra justo después: si el cobro falla, la factura de Billin ya está emitida y enviada (patrón [factura-renovacion-emitida-antes-del-cobro](../patrones/factura-renovacion-emitida-antes-del-cobro.md)).
  - Rama legacy (flag apagado): solo envía el PDF de Stripe si `paid` (`:396`).
- Deduplicación por id de factura de Stripe en el tracking (`PROCESSED`/`SKIPPED`): `my-expenses-stripe-invoice.subscriber.ts:81-110`.
- El consumidor corre en `tortilla-consumer-*`: sus logs (`[CreateMyExpensesInvoiceUseCase]`, `[StripeMyExpensesInvoiceService]`) no salen con `logs.py`, que solo mira `tortilla`. Citan el **número** de Stripe (`2021FBE-…`), no el `in_…`.
- No hay rectificativa automática si una renovación nunca se cobra: `invoice.voided` y `invoice.marked_uncollectible` no se tratan.

## Saldo a favor y próxima factura (leído en v5.161.1 y gofre v1.289.2, 2026-12-28, BO-18246)

- El cambio de plan usa `proration_behavior: 'always_invoice'` (`libs/stripe/src/subscriptions/stripe-subscriptions-imperative.service.ts:421`). Una bajada genera una factura negativa; en BO-18246 su importe pasó al saldo del cliente de Stripe (`ending_balance` negativo = a favor del cliente).
- El saldo no se guarda en la base de datos: `GET /subscriptions/me` ampliado lo pide a Stripe (`getInvoicing`, `libs/stripe/src/customers/stripe-customer.service.ts:185-213`).
- `mapRawInvoice` (`:634-672`): `appliedBalance = starting_balance - ending_balance` y `amountDue = total + appliedBalance`.
- gofre, «Próxima factura»: la cabecera muestra `amountDue` (`ExpandableHeader.tsx:67`); el desglose, `total`, `appliedBalance` y `amountDue` (`ExpandableTotals.tsx`); `balance` sale como «Saldo a tu favor por regularización» (`ExpandableResume.tsx`).
- La bajada emite una rectificativa `R<año>…` que aparece como gasto en el negocio del cliente: `find_documents {businessId}` da el importe y la fecha del saldo.

## Cuentas de DelSol (SDS) (leído en v5.161.1, 2026-12-30, BO-18274)

- «SDS» en los tickets es Software DELSOL. Sus cuentas propias llevan el tenant `TS_DelSol` y una suscripción `external` (`plan_unlimited_external`) sin `licensePack` ni `partner`. Las licencias de gestoría con `partner: contasol` van por otra vía (ver [licencias](licencias.md)).
- No se renuevan solas: DelSol envía `PUT /v1/subscriptions/:id` (contenedor `pantumaca`) con `endDate` a un año, acabada en `T10:00:00`. El caso de uso guarda la fecha y regenera los assets (`libs/subscriptions/src/use-cases/update-subscription-partner.use-case.ts:36-37`).
- Esa ruta rechaza las suscripciones de Stripe con 400 `stripe-subscription-not-allowed` (`subscription.controller.ts:73-78`): si el cliente contrata con tarjeta, el partner ya no puede renovarle.
- Un mismo despacho puede tener dos negocios con el mismo NIF: el suyo y el de gestoría (`type: bookkeeping`), con usuarios distintos.
