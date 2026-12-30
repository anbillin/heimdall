---
patron: stripe-precio-antiguo-renovacion-plan-caduca
area: suscripciones
estado: confirmado
tickets: [BO-18149, BO-18226]
primera_vez: 2026-09-14
ultima_revision: 2026-12-22
version_analizada: tortilla v5.161.1
---

# Tras renovar en Stripe, el plan «caduca» y desaparecen funciones (contador de escaneos)

## Síntoma (como lo cuenta el usuario)

- «Ha vuelto a desaparecer el contador de escaneos», cada mes y en las mismas fechas: unos días después de la renovación del plan.
- En realidad se pierden todos los permisos del plan; el contador de OCR es lo más visible.
- SAT lo resuelve a mano y al mes siguiente vuelve a pasar.

## Señales para reconocerlo

En los datos (`find_subscriptions`, `find_assets`):

- Suscripción Stripe activa (`endDate: null`) con `nextPaymentDate` en el pasado.
- Su único asset vivo tiene `endDate = nextPaymentDate + 14 días` y un `createdAt` en el minuto de la renovación, a veces **posterior** a su `endDate` (nace caducado).

En los logs (`tortilla`):

- `HTTP POST /stripe/hooks [500]` repetido (reintentos de Stripe) con `"type":"invoice.paid"` y `"billing_reason":"subscription_cycle"`.
- En el mismo segundo y pod: `[error] Cannot read properties of null (reading 'subscriptionProduct')` en `updatePaidSubscription`. **La severidad es INFO**: no se ve filtrando por `ERROR`.
- El precio de la línea es uno antiguo: `price_1IsVII…` (Pro mensual), `price_1ILV9S…` (Ilimitado mensual), `price_1ILV9g…` (Ilimitado anual) o, sin observarlo aún, `price_1IsVJ5…` (Pro anual).
- La URL no lleva uuid: busca por el id de Stripe de la suscripción (`sub_…`, campo `providerId` de la suscripción) con `--ids`.

Variante «suscripción corregida, asset no» (BO-18226):

- La suscripción ya tiene `nextPaymentDate` futuro, pero su `updatedAt` es anterior a la corrección y el único asset tiene `endDate` vencida. La fecha se cambió fuera del ORM (sin `PUT /admin/subscriptions`, sin `SUBSCRIPTION_UPDATED`) y nada regeneró el asset.
- El asset suele tener `createdAt` 2026-12-21 hacia las 10:46: es el `customer.subscription.updated` de la migración de precio en Stripe, que lo recreó con la fecha congelada.
- El token nuevo (p. ej. SAT con `login-token`) da 403 `ocr::scan not available` / `ecommerce::shopify not available`.

## Causa

Comprobado en logs, datos y código (v5.161.1):

1. El reprecio (BO-15495/BO-15634) **sustituyó** en `stripe_price` los ids de precio antiguos por los nuevos (SQL manual de producción en el comentario de `libs/orm/migrations/Migration20260706120000.data.js`). Las suscripciones que siguen en Stripe con el precio antiguo ya no lo encuentran. Que el SQL se ejecutara es inferencia: cuadra con los fallos, pero la tabla no se ha consultado.
2. `updatePaidSubscription` usa `stripePrice.subscriptionProduct` sin comprobar `null` (`libs/stripe/src/subscriptions/stripe-subscriptions-reactive.service.ts:97-107`): `invoice.paid` devuelve 500 y `nextPaymentDate` no avanza.
3. `afterSubscriptionUpdated` recrea los assets en la renovación sin mover `nextPaymentDate` (`stripe-subscriptions-effects.service.ts:373-382`), y `reconcileSubscriptionFromRemotePrice` descarta `current_period_end` (`stripe-subscriptions-reactive.service.ts:173`, `:197`). El asset sale con `endDate` vieja + 14 días.

## Qué hacer

- Fix propuesto (sin aplicar; prompt en `informes/BO-18149/prompt-implementacion.md`, fuera de git): tolerar el precio desconocido en `updatePaidSubscription` usando `period.end`, y mover `nextPaymentDate` con `current_period_end` en `afterSubscriptionUpdated`.
- Para corregir datos, **guardar la suscripción desde el backoffice** (`PUT /admin/subscriptions/:id` llama a `afterUpdate` y regenera el asset con `nextPaymentDate + 14`). No editar `nextPaymentDate` por SQL ni el asset a mano: así suscripción y asset quedan desacoplados (BO-18226).
- Datos: volver a dar de alta los precios antiguos en `stripe_price` o migrar esas suscripciones en Stripe (decisión de negocio). Después, recalcular `nextPaymentDate` y los assets de cada negocio. Si se arregla solo lo segundo, vuelve a fallar en la siguiente renovación.

## Historial

- 2026-12-18 · BO-18149 · dos clientas, Pro mensual y Pro «anual» que Stripe cobra como mensual. Alcance medido: 8 suscripciones con fallo persistente desde el 2026-09-14, todas con el plan caducado el 2026-12-18. Fallo aparte observado: `invoice.paid` con `Cannot destructure property 'province' of 'owner.address'` (precio `price_1IsVEa…`).
- 2026-12-22 · BO-18226 · uno de los 8 de BO-18149 (Ilimitado mensual). El 21-dic a las 10:46 la migración de precio en Stripe envió `customer.subscription.updated` con `current_period_end` correcto, pero `reconcileSubscriptionFromRemotePrice` no escribió nada porque el precio local ya cuadraba (`reactive:197-199`), y el asset se recreó con la fecha congelada (`effects:373-382`). Después, `nextPaymentDate` se corrigió fuera del ORM (`updatedAt` sin cambiar, sin `PUT` registrado) y el asset no se regeneró: lo arreglaron editando el asset a mano. **Otros 4 del lote (Ilimitado anual) quedaron igual, sin plan** (`d4327e21…`, `a4154cd0…`, `b4dc0069…`, `cb834cb0…`). Los que cambiaron de precio local a las 10:46 (B, `d75ebddc…`) se corrigieron solos por `syncSubscriptionToStripePrice` (`reactive:238`).
