---
patron: stripe-saldo-a-favor-retirado
area: suscripciones
estado: confirmado
tickets: [BO-18246]
primera_vez: 2026-12-28
ultima_revision: 2026-12-28
version_analizada: tortilla v5.161.1, gofre v1.289.2
---

# Saldo a favor por bajada de plan que no se aplica: alguien lo puso a 0 en Stripe

No es un fallo de código. Está confirmado que el saldo se retiró; en BO-18246 no se sabe quién ni por qué.

## Síntoma (como lo cuenta el usuario)

- «Tiene un saldo a favor en Stripe, pero la próxima renovación sale por el importe íntegro».

## Señales para reconocerlo

- En Stripe hay una factura negativa «Pagada». Es el origen del saldo, **no** el saldo disponible: SAT los confunde.
- En los logs, la factura de la bajada trae `ending_balance` negativo y un `customer.updated` posterior trae `"balance":0` con `"previous_attributes":{"balance":-N}`.
- No hay ninguna factura entre los dos eventos. Si la hay, puede que el saldo se consumiera de forma legítima.

## Causa

- El saldo solo vive en Stripe. En tortilla no se ha encontrado código que lo ajuste, y `afterCustomerUpdated` solo sincroniza el email de facturación (`libs/stripe/src/customers/stripe-customer-effects.service.ts`).

## Qué hacer

- Buscar los webhooks por `cus_…` desde la bajada de plan (receta en [herramientas](../herramientas.md)).
- Ver en Stripe el autor y la nota del movimiento de saldo, y si hubo devolución por otra vía. Reponerlo solo si no la hubo.

## Historial

- 2026-12-28: BO-18246. Saldo de 83,72 € creado el 28-09-2026 y puesto a 0 el 02-10-2026, sin factura ni `charge.refunded` entre medias.
