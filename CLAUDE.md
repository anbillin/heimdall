# Heimdall

Workspace del producto de facturación con dos usos:

- **Incidencias de usuario** (tickets de Jira que redacta SAT): skill `/incidencia <CLAVE-JIRA>`, que cruza ticket, datos de producción, logs y código desplegado. Relanzada sobre una incidencia ya investigada (`/incidencia <CLAVE-JIRA> <duda o novedad>`), la retoma sin repetir la investigación.
- **Refinamiento de tareas** (historias de Jira que redacta Producto): skill `/refinamiento <CLAVE-JIRA>`, que cruza la tarea, el diseño de Figma y el código de `development`, y prepara preguntas para Producto, informes y prompt de implementación. Relanzada con las respuestas, los actualiza.

## Reglas

- **Solo lectura.** No escribas en producción, ni en Jira, ni en `repos/`. Las correcciones de datos y de código se entregan como propuesta, nunca se ejecutan ni se aplican.
- **Datos personales.** En informes y en `conocimiento/` usa identificadores internos (uuid de negocio, usuario, documento) e identificadores de documento (p. ej. `GM21`). No copies emails, NIF, nombres, teléfonos ni direcciones de clientes o de sus contactos. Si el ticket trae credenciales, datos de tarjeta o datos de categorías especiales, no los proceses: avisa para que se retiren.
- **Hechos, inferencias e hipótesis** van siempre separados. Un hecho lleva la consulta o el `fichero:línea` que lo respalda. Una hipótesis lleva cómo confirmarla.
- No inventes rutas, campos ni consultas: si no lo has leído, dilo.

## Sistema

| Nombre | Qué es | Dónde leerlo |
|---|---|---|
| tortilla | API (NestJS, MikroORM 5, PostgreSQL) | `repos/tortilla` (`apps/tortilla-api`, `libs/`, `modules/`) |
| gofre | Aplicación web del cliente | `repos/gofre` |
| gofrera | Backoffice interno; usa `/admin/*` de tortilla | — |
| gofrera-mcp | MCP de solo lectura sobre `/admin/*` | servidores `gofrera-pro` y `gofrera-support` |

`repos/tortilla` y `repos/gofre` son worktrees para `/incidencia`: cada uno está en su rama de hotfixes vigente (`origin/hotfix/batch-from-X-Y-Z`, la que agrupa los fixes sobre el tag desplegado o sobre uno pendiente de subir) y, si no existe, en el tag desplegado. `repos/BASE.txt` dice por repo el tag desplegado, la base elegida y su commit. El análisis y los prompts de implementación de incidencias van sobre esa base, no sobre `development`. `repos/tortilla-dev` y `repos/gofre-dev` están en `origin/development` (para `/refinamiento`). Se actualizan con `scripts/sync-repos.sh`. Si no existen, pídele al usuario que lo ejecute.

## Datos (MCP `gofrera-pro`)

- `find_user` (email) → negocios del usuario. Un usuario puede tener varios.
- `get_business_overview` (negocio) → usuarios, suscripciones, documentos recientes, configuración fiscal.
- `find_documents` (siempre acotado a negocio o identificador) para documentos legacy; `find_invoices` para facturas Verifactu.
- `get_document_timeline` → historial de estados y envíos de un documento.
- `search_entity` / `get_entity` para el resto (`payments`, etc.); `list_admin_entities` enumera lo disponible.
- Pagos: `Payment` se relaciona con el negocio por `owner` y con los documentos por `documents` (muchos a muchos; `invoices` para Verifactu) — `repos/tortilla/libs/entities/src/payment/models/payment.entity.ts`. Filtros a probar en `search_entity`: `{"owner":"<negocio>"}` acotado por fecha, o `{"documents":{"id":"<documento>"}}` (este segundo no está comprobado contra la API).
- `gofrera-support` es el entorno de soporte: sirve para probar el flujo, no contiene los datos del cliente real.

## Diseño (MCP `figma`)

Servidor remoto de Figma (`.mcp.json`); se autoriza una vez con `/mcp`. Lo usa `/refinamiento` para leer los frames enlazados en la tarea (`get_design_context`, `get_screenshot`, `get_metadata`). Si no está autorizado o no hay acceso al fichero, se piden capturas al usuario.

## Logs (Google Cloud Logging, proyecto `billin-pro`)

Usa `python3 scripts/logs.py`, no `gcloud` a mano: cada evento ocupa 12–17 KB.

```bash
python3 scripts/logs.py --ids <uuid> [<uuid>…] --desde 2026-12-03T10:15Z --hasta 2026-12-03T10:25Z
python3 scripts/logs.py --sesion <sessionId> --desde … --hasta …
python3 scripts/logs.py --texto CreateMultiplePaymentsUseCase --desde … --hasta …
python3 scripts/logs.py --fichero export.json --ids <uuid>
```

Convenciones de tortilla que condicionan la búsqueda:

- Las líneas **no llevan** `businessId` ni `userId`. Se busca por uuid de entidad (aparecen en URLs, cuerpos y eventos) y por ventana temporal.
- `[sessionId]` viene de la cabecera `x-session-id` del navegador: agrupa todo lo que hizo el usuario en esa sesión. Encuentra una línea por uuid y amplía con `--sesion`.
- `[reqId]` es **por evento publicado**, no por petición HTTP. No sirve para agrupar una petición.
- Línea de acceso HTTP: método, URL, `[estado]`, cuerpo y duración. Se escribe al terminar la petición.
- `EMIT EVENT production.<ENTIDAD>_<ACCION>` lleva `originalEntity`, `entity` y `changes`. **`changes` es lo que el UPDATE escribió; `entity` es el estado en memoria.** Si un campo cambia entre `originalEntity` y `entity` y no está en `changes`, no llegó a la base de datos. `logs.py` lo marca como `!! NO ESCRITO en BBDD`.
- Muchos fallos no dejan `ERROR` ni respuesta ≥400. No filtres solo por severidad.
- La ventana sale de los `createdAt` / `updatedAt` de las entidades implicadas (±5 min), no de la fecha del ticket.

`gcloud` debe tener sesión (`gcloud auth login`); el proyecto por defecto de la máquina es otro, `logs.py` ya pasa `--project=billin-pro`.

## Salidas

- `informes/<CLAVE>/informe.md`, `respuesta-sat.md` y, si hay fix de código que proponer, `prompt-implementacion.md` (uno por repo si toca los dos; fuera de git). También los logs que sustentan el informe (`logs-*.txt`) y, cuando la incidencia se retoma, `seguimiento.md` con una entrada fechada por duda o novedad.
- `refinamientos/<CLAVE>/` (fuera de git): `01-solicitud.md`, `02-resumen-ejecutivo.md`, `03-implementacion.md`, `04-plan-pruebas.md` (para QA), `05-prompt-implementacion.md` (uno por repo si toca los dos) y `preguntas-producto.md`.
- `conocimiento/` (en git, sin datos personales): memoria entre incidencias y refinamientos (`sistema/` lo leen y actualizan las dos skills). `INDICE.md` es la entrada; `patrones/` son fallos diagnosticados, `sistema/` cómo funciona cada área, `herramientas.md` recetas y limitaciones de las consultas. La skill lo lee al empezar y lo actualiza al terminar.

## Mantener los patrones al día

Cuando el usuario diga que un fix se ha confirmado, fusionado o desplegado, actualiza el `estado` del patrón en su fichero y en `conocimiento/INDICE.md` (`hipótesis` → `confirmado` → `fix en curso` → `corregido en vX.Y.Z`), con una línea en su historial.

## Pruebas

```bash
python3 -m unittest discover -s tests -v
```
