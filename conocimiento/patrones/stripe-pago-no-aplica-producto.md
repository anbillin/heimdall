---
patron: stripe-pago-no-aplica-producto
area: suscripciones
estado: confirmado
tickets: [BO-18200]
primera_vez: 2026-12-03
ultima_revision: 2026-12-21
version_analizada: tortilla v5.161.1
---

# Paga un plan en Stripe pero la cuenta se queda con el anterior (precio y producto no cuadran)

## Síntoma (como lo cuenta el usuario o SAT)

- «En Stripe figura el plan Pro activo y cobrado, pero en la aplicación (y en Zendesk) sigue el Básico.»
- No tiene las funciones ni los límites del plan que paga.

## Señales para reconocerlo

En los datos (`find_subscriptions`, `subscription-products`):

- La suscripción Stripe tiene un `price` que no es el de catálogo de su producto: p. ej. `plan_basic_monthly` con `price: 17` (Pro mensual) o `plan_basic_yearly` con `price: 168` (Pro anual).
- Los assets son del producto viejo.

En los logs (`tortilla`, busca por el `sub_…` de `providerId`):

- `SUBSCRIPTION_UPDATED` cuyo `changes` lleva `price` (y a veces `providerId` y `nextPaymentDate`) **sin** cambio de producto, justo tras `POST /stripe/hooks` con `invoice.paid`.
- Variante «suscripción nueva»: antes, `[StripeSubscriptionsEffects] Syncing subscription for business <negocio>: local=sub_A -> active=sub_B`. La factura lleva `billing_reason: subscription_create`. Minutos después llega `customer.subscription.deleted` de `sub_A`, sin efecto.
- Variante «bajada y cobro de plan superior»: `lastDowngradeDate` del día anterior y un `invoice.paid` con el precio del plan superior.
- Sin errores ni 4xx/5xx.

## Causa

Comprobado en código, logs y datos (v5.161.1):

- `updatePaidSubscription` (`libs/stripe/src/subscriptions/stripe-subscriptions-reactive.service.ts:90-134`) carga el producto del precio de la factura y solo lo usa para calcular `nextPaymentDate` (`:119`). Escribe `price` y `providerId`, pero no llama a `assignProduct` ni actualiza `StripeSubscription.stripePrices`. El alta (`:64`) y `changeProductSubscription` (`:245`, `:252`) sí lo hacen.
- `syncActiveStripeSubscription` (`stripe-subscriptions-effects.service.ts:618-650`) solo re-apunta `stripeSubscriptionId`.
- `customer.subscription.created` no se trata en el webhook.

Inferencia sin reproducir: en la siguiente renovación, `customer.subscription.updated` → `getNewPrices` (`stripe-subscriptions-effects.service.ts:489-502`) detecta el precio nuevo y `changeProductSubscription` corrige el producto. Hasta entonces el cliente vive con el plan viejo.

Riesgo asociado (sin observar): si `customer.subscription.deleted` de la suscripción vieja llega antes que `invoice.paid` de la nueva, `afterSubscriptionCancelled` (`:283-307`) cancela la suscripción local.

## Qué hacer

- Datos: cambiar el producto de la suscripción desde el backoffice. Esto regenera los assets (`apps/shared/admin/admin/admin.controller.ts:439-443`). El usuario debe volver a iniciar sesión.
- Fix propuesto (sin aplicar; prompt en `informes/BO-18200/prompt-implementacion.md`, fuera de git): asignar el producto del precio pagado en `updatePaidSubscription` y guardar ese precio en `stripePrices`. Decisión de producto pendiente: qué manda si hubo una bajada de plan previa.
- Detección: `search_entity("subscriptions", {"provider":"stripe","endDate":null,"products":{"productId":"plan_basic_monthly"},"price":{"$gt":8}})` y lo mismo para el resto de planes con su precio de catálogo. Ojo: los precios antiguos (15/150/24/240) siguen vigentes en algunos Pro e Ilimitado y no son este fallo.

## Historial

- 2026-12-21 · BO-18200 · Básico mensual → Pro mensual con una suscripción nueva en Stripe el 2026-12-17 (probablemente creada desde el panel de Stripe, sin confirmar). Medido: 1 caso de Básico mensual y 1 de Básico anual con precio de Pro (variante bajada y cobro, 2026-12-03), sin ticket.
