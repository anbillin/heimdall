---
area: usuarios-negocios
version_leida: tortilla v5.161.1
ultima_revision: 2026-12-21
---

# Usuarios, negocios y miembros

Leído en BO-17931.

- Un usuario puede pertenecer a varios negocios: hay una fila `business-users` (usuario, negocio, rol) por negocio. Roles vistos: `owner` y `bookkeeper` (la gestoría).
- Las gestorías dan de alta negocios cliente por API (`registeredFrom: "API"`). Cada alta crea un usuario owner con el email que pase la gestoría, así que una misma persona puede acabar con un usuario distinto por negocio.
- Invitar a un negocio: `POST /user-invitations` (`apps/tortilla-api/src/user-invitation/user-invitation.controller.ts:62`) y `POST /user-invitations/:id/redeem` (`:268`).
- Transferir la propiedad: `POST /business-users/transfer-ownership` (`apps/tortilla-api/src/business/business-user.controller.ts:85-87`), solo el owner actual (`libs/businesses/src/use-cases/transfer-ownership/transfer-ownership.use-case.ts:42-43`).
- No hay fusión de negocios: cada NIF tiene sus series y documentos.
- Consulta: `search_entity business-users {"business": {"$in": [<ids>]}}` funcionó el 2026-12-21 (antes, `{"user": …}` había dado 500). Trae los negocios y usuarios completos, con datos personales.
