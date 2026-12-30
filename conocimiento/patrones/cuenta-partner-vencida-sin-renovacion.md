---
patron: cuenta-partner-vencida-sin-renovacion
area: suscripciones
estado: confirmado
tickets: [BO-18274]
primera_vez: 2026-12-30
ultima_revision: 2026-12-30
version_analizada: tortilla v5.161.1
---

# Cuenta de DelSol (SDS) «cancelada»: la renovación del partner no llegó a Billin

No es un fallo de código. Está confirmado que la renovación no llegó; el motivo depende del partner.

## Síntoma (como lo cuenta el usuario)

- «Cuenta cancelada, es una cuenta SDS». SDS ve una renovación en su sistema y deriva el caso a Billin.

## Señales para reconocerlo

- Negocio con tenant `TS_DelSol` y suscripción `external` sin `licensePack`, con `endDate` pasada.
- `updatedAt` de la suscripción anterior al vencimiento (en BO-18274, el día del alta).
- En `pantumaca` no hay `PUT /v1/subscriptions/<id>` para ella, y sí para otras cuentas del tenant esos días.

## Causa

- DelSol prorroga cada cuenta con `PUT /v1/subscriptions/:id` y una `endDate` acabada en `T10:00:00` (`apps/pantumaca/src/custom/subscription/controllers/subscription.controller.ts:63`). Sin esa llamada, el plan `external` caduca en su fecha, sin gracia.
- Hipótesis en BO-18274: el partner ve la renovación de las licencias de **otra cuenta con el mismo NIF** (gestoría), no la de esta.

## Qué hacer

1. Buscar otras cuentas del despacho: `find_user` por el dominio del correo y `find_business` por el NIF **con y sin prefijo `ES`** (la búsqueda es exacta).
2. Mirar los packs de la gestoría y a qué suscripciones se asignaron.
3. Pedir a DelSol el identificador de la suscripción renovada y que reenvíe la renovación.
4. Solo con su confirmación, cambiar la `endDate` desde gofrera (regenera los permisos). Nunca editar solo el asset.

## Historial

- 2026-12-30: BO-18274. Tres licencias de la gestoría renovadas el 24-12; la cuenta propia, vencida el 23-12.
