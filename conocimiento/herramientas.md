# Herramientas: recetas y limitaciones

Lo que funcionó y lo que no al consultar. Añade aquí cada tropiezo para no repetirlo. Fecha entre paréntesis = cuándo se observó.

## gofrera-mcp (`gofrera-pro`)

Recetas:

- Encontrar el negocio a partir del ticket: `find_documents` con `identifier` y `userEmail` devuelve el documento y su negocio en una sola consulta (2026-12-16).
- Pagos de un cliente en un negocio: `search_entity` sobre `payments` con `{owner, contact}` y rango de `createdAt` (2026-12-16).
- Un pago concreto, también si está borrado: `get_entity payments <uuid>`.

- Saber si se borraron pagos: `search_entity payments` con `limit: 1` da el total en `pagination.count`; compáralo con los `PAYMENT_CREATED` de la misma ventana (2026-12-16).

- Negocio de un usuario: `search_entity business-users {"user":"<userId>"}` devuelve el negocio completo, con los campos de Verifactu. `search_entity businesses {"users":{"user":…}}` devolvió 500 (2026-12-16).

- «Se pierden facturas» o «se repite el número»: compara `find_documents {businessId, serialCode, includeDeleted: true, limit: 1}` (`count`) con `lastNumber` e `initialNumber` de `search_entity document-series {owner}`. Si `count = lastNumber - initialNumber + 1`, no hay huecos ni números repetidos. Añade `status: DRAFT` para ver los borradores (2026-12-21).
- Sin identificador de documento en el ticket: `find_documents {businessId, createdFrom, createdTo, fields:[identifier, concepts]}` en los días previos y buscar en `concepts` el texto que cita SAT. Con muchas líneas se trunca a 32 KB: parte el rango (2026-12-16).

Limitaciones:

- `search_entity business-users {"user": …}` devolvió 500 el 2026-12-16 (antes funcionaba). Alternativa: `find_documents {userEmail}` da el negocio en `owner`, y `get_business_overview` sus usuarios.
- `search_entity payments` con `includeDeleted: true` **no** devolvió pagos borrados; `get_entity` sí. Los uuid de pagos borrados salen de los logs (`PAYMENT_CREATED`, `DELETE /payments`) (2026-12-16).
- `fields` no recorta las relaciones (`documents`): las respuestas de `payments` son grandes y se truncan. Acota por fecha y pide pocas filas (2026-12-16).
- Si se cambia `config/gofrera-production.env` con el servidor ya arrancado, sigue con la configuración anterior hasta `/mcp reconnect gofrera-pro`. Síntoma: `fetch failed` o 401 (2026-12-16).
- Un 401 indica token de otro proyecto de Firebase o URL equivocada; un 403, que falta el grupo de backoffice.

- Valores por defecto del negocio (régimen fiscal, plantilla): `search_entity default-values {"owner": "<negocio>"}`. Con `business` devuelve 500 (2026-12-16).
- Tickets de un negocio, con total en `pagination.count`: `search_entity documents {"owner", "receiptStatus": "IS_RECEIPT", "createdAt"}` (2026-12-16).
- `find_documents` con `fields` que no existen (`isTicket`, `origin`, `externalId`) devuelve 500, no un error claro (2026-12-16).
- `search_entity documents` sin `owner` (todo el sistema) funciona con rangos de `createdAt` de hasta una semana. Con un mes o más, o a veces con `$ne`, devuelve 500: parte el rango y reintenta una vez (2026-12-17).
- `fields` tampoco recorta la relación `owner` en `documents`: la respuesta trae nombre fiscal, NIF, teléfono y email del negocio. No copies nada de eso a `informes/` (2026-12-17).
- Saber si un documento viene de la integración nativa de Shopify o de un conector de terceros: `source` (`shopify` frente a `api`). Las líneas de todos los documentos de API de un negocio: `search_entity documents {"owner", "source": "api"}` con `fields: [identifier, concepts]` (28 filas sin truncar) (2026-12-17).
- Catálogo con referencias y stock: `search_entity products {"owner"}` con `fields: [id, name, reference, availableStock]` (2026-12-17).
- Contar tickets de la API: `{"receiptStatus":"IS_RECEIPT","source":"api"}` (valores de `source` en `libs/common/src/enum/document-source.enum.ts`) (2026-12-17).
- `get_entity documents` de un documento BAI ocupa ~50 KB por la firma XML. Para ver unos campos, usa `search_entity documents` con `fields` (2026-12-16).

- Suscripción y permisos de un negocio: `find_subscriptions {businessId, includeDeleted}` y `find_assets {businessId, includeDeleted}`. Del asset vivo, compara `endDate` con `nextPaymentDate + gracePeriodDays` y con su `createdAt` (2026-12-18).
- Pasar de un `sub_…` de Stripe a su negocio: `search_entity subscriptions {"providerId":{"$in":[…]}}` con `fields`. La relación `business` viene entera (nombre, NIF, email): no lo copies (2026-12-18).
- `stripe_price` y `stripe_subscription` no están expuestas en `gofrera-mcp`: el precio de Stripe solo se ve en el cuerpo de los webhooks (2026-12-18).
- `search_entity assets` con `fields` sigue trayendo el `product` completo y se trunca a ~30 filas: pide `fields` sin `product` o acota más (2026-12-18).

## scripts/logs.py y Cloud Logging

Recetas:

- Empezar por los uuid de los documentos; con el `sessionId` que salga, repetir con `--sesion`.
- Guardar la salida en `informes/<CLAVE>/logs-*.txt` para citarla en el informe.

- Medir el alcance de un fallo en un día: `--texto` con el log del caso de uso y `--json`, y después `--sesion` por cada sesión (187 sesiones, 6 en paralelo, pocos minutos) (2026-12-16).
- Un usuario puede tener varias sesiones el mismo día: busca también por el uuid del negocio, que sí aparece en `owner` de los eventos (2026-12-16).

Limitaciones:

- `--limit` es 300 por defecto y recorta sesiones largas: mira el `AVISO` final y sube el límite (2026-12-16).
- `--sesion` trae cuerpos con datos personales (login, configuración de correo): filtra antes de guardar en `informes/` (2026-12-16).
- `--ids` y `--texto` juntos se combinan con OR, no con AND (2026-12-16).
- `--ids` solo encuentra líneas que contienen el uuid. Los logs de caso de uso sin uuid (p. ej. "Batch save completed") hay que buscarlos con `--texto` en la misma ventana (2026-12-16).
- `!! NO ESCRITO en BBDD` es una marca de `logs.py`, no texto de los logs: no se puede buscar con `--texto`. Para medir cuántas veces ocurre, busca el caso de uso con `--texto` y cuenta las marcas en la salida.
- `concepts` en `changes` sin cambio real no es una edición, pero en pagos múltiples es la señal del fallo; `logs.py` lo indica como "en changes sin cambio real de valor".
- Retención de logs: límite sin comprobar; al menos 8 semanas (ver más abajo).

- `--ids` y `--texto` aceptan varios valores. Las ventanas de más de 24 h se rechazan (`Ventana de más de 24 h: acótala`): para comparar varios días, lanza un día por proceso en paralelo con `--json` (2026-12-16).
- Las peticiones de un usuario que inicia un flujo desde otra pestaña o modal (p. ej. la firma de Verifactu) pueden ir en una sesión distinta. Busca las sesiones con `--ids <negocio>` y abre cada una (2026-12-16).
- Las sesiones traen tokens de login en la URL (`/auth/login-token/…`), móviles en los cuerpos y enlaces de firma (`sign_token`). Redacta todo eso antes de guardar nada en `informes/` (2026-12-16).

- `logs.py` muestra `EVENTO PRODUCT_STOCK_UPDATE id=?` sin carga, ni con `--json`. Para ver qué productos movió, lee esa única entrada con `gcloud logging read '… textPayload:"PRODUCT_STOCK_UPDATE" AND textPayload:"<documento>"' --project=billin-pro --limit=2 --format='value(textPayload)'` y extrae solo `"products":[…]` con un script (2026-12-16).
- Para medir cuánto tarda un endpoint, `--texto "<trozo de ruta>"` (p. ej. `draft/submit`) en una ventana de una hora: la línea HTTP trae la duración (2026-12-16).

- `logs.py` busca por defecto solo en el contenedor `tortilla`. Los webhooks de integraciones (Shopify) están en `pantumaca`: usa `--contenedor pantumaca`. Con el contenedor equivocado devuelve 0 entradas, sin avisar (2026-12-16).
- Webhooks de Shopify de un negocio en varias semanas: `gcloud logging read` directo con `container_name="pantumaca"` y `textPayload:"webhooks/documents/<negocio>"` (376 entradas en 8 semanas). El cuerpo trae datos personales: guárdalo fuera de `informes/` y extrae solo lo necesario con un script (2026-12-16).
- La API pública (`/v1/...`) también va en `pantumaca`: la creación de documentos y pagos por API solo sale con `--contenedor pantumaca`. Las ediciones posteriores desde la web van en `tortilla` (2026-12-17).
- Los cuerpos HTTP se truncan a unos 400 caracteres (`…`): un campo que va después de `lines` (p. ej. `isPaid`) puede no verse. Para saber si un documento nació pagado, mira el `DOCUMENT_UPDATED` del primer pago: si no trae `paidStatus: NOT_PAID -> …`, ya era `PAID` (2026-12-17).
- Medir en un día si llegan pagos a documentos ya cobrados: `--texto "POST /v1/payments" --json --limit 5000` en `pantumaca`, extraer `documentsIds` y relanzar `--ids` en lotes de 40 (6 en paralelo, unos minutos). Después cuenta los `DOCUMENT_UPDATED` con `totalAmountFromPayments: 0 -> X` sin cambio de `paidStatus` (2026-12-17).
- Retención: el 2026-11-06 seguía disponible el 2026-12-17 (6 semanas en `pantumaca` y `tortilla`).
- Retención: el 2026-12-16 seguían disponibles logs de `pantumaca` del 2026-10-20 (8 semanas).

- Con stock activado, un documento emitido cuyas líneas llevan `productId` publica `PRODUCT_STOCK_UPDATE`, que se encuentra con `--ids <documento>`. Si solo aparece `DOCUMENT_CREATED`, no hubo movimiento de stock (2026-12-17).
- En Bash, `cd <Heimdall> && mkdir informes/…` llegó a resolverse contra `repos/tortilla` (cwd heredado) y lo bloqueó la regla de solo lectura: usa rutas absolutas para `informes/` (2026-12-17).

- Webhooks de Stripe: `POST /stripe/hooks` no lleva uuid en la URL. Busca con `--ids <sub_…>` (aparece en el cuerpo). `logs.py` recorta el cuerpo antes de `type`: para ver el tipo de evento y el precio, lee la entrada con `gcloud logging read '… textPayload:"<evt_…>"' --format=json --limit=2` y extrae con un script `"type"`, `billing_reason` y `"price":{"id"` (2026-12-18).
- El error de un 500 de webhook está en una línea aparte, `[error] …`, del mismo pod y segundo, y **con severidad INFO**. Recetario: `resource.labels.pod_name="<pod>" AND timestamp en ±1 s AND textPayload:"[error]"` (2026-12-18).
- Alcance de webhooks fallidos en meses: `gcloud logging read '… textPayload:"/stripe/hooks" AND textPayload:"[500]" AND textPayload:"invoice.paid"'` sin tope de 24 h (178 entradas en 3,5 meses) y agrupar por `sub_…` con un script (2026-12-18).
- Retención: el 2026-12-18 seguían disponibles logs de `tortilla` del 2026-09-14 (más de 13 semanas) (2026-12-18).
- Retención: el 2026-12-21 **no** había logs de `tortilla` del 2026-06-01 ni del 2026-02-28 (`gcloud logging read` sin filtro de texto, 0 entradas). El límite está entre 14 semanas y unos 6 meses (2026-12-21).
- Los crons y consumidores (liberación de licencias, `CONSUME EVENT`, etc.) escriben en `tortilla-consumer-0N` y `tortilla-file-and-inbox-consumer`, no en `tortilla`. `logs.py` solo lee un contenedor (`--contenedor`): para ver todo, `gcloud logging read` con `resource.labels.container_name=~"tortilla"` (y `OR =~"pantumaca"` si interviene la API pública) (2026-12-21).
- En Bash, un `cd <Heimdall>` previo no siempre vale: las rutas relativas de `conocimiento/` llegaron a resolverse en `repos/tortilla` y la regla de solo lectura las bloqueó. Usa rutas absolutas o Write/Edit (2026-12-21).
- `logs.py` muestra la sesión recortada (`ses=9c849e32`). `--sesion` acepta ese prefijo de 8 caracteres, porque filtra por texto (2026-12-21).
- `gcloud` caduca la sesión: `Reauthentication failed. cannot prompt during non-interactive execution` → pedir `! gcloud auth login` al usuario (2026-12-18).
- En zsh, `set -- $var` no parte por espacios: para lanzar `gcloud` en bucle con ventanas calculadas, hazlo desde Python con `subprocess` (2026-12-18).

## Figma (MCP `figma`)

- Autorizado desde el 2026-12-16. Si solo expone `authenticate`, se autoriza con `/mcp`.
- El enlace de la tarea puede llevar a la portada de una sección. Pide `get_metadata` sin `nodeId` para ver las páginas y después una captura de la página entera: muestra todo el flujo (2026-12-16).
- `get_metadata` de una página completa ocupa ~180 KB y se guarda en fichero: extrae solo los nodos de primer nivel con un script.
- Los textos que Producto deja en widgets «Notes» y en capturas pegadas no salen en los metadatos: hay que ver la imagen. `get_comments` trae también los comentarios resueltos, que pueden señalar decisiones sin escribir.

## Jira (MCP `atlassian`)

- `cloudId` es `ff18dfe1-9ddf-4a92-84e3-f793c921dbd4` (sitio `billin.atlassian.net`). Con `teamsystem.atlassian.net` falla con «isn't explicitly granted» (2026-12-16).

- La conexión usa el endpoint V1, que se retira el 2027-03-01: habrá que cambiar la URL en `.mcp.json` antes (2026-12-16).
- Las capturas del ticket son adjuntos de Zendesk y no se descargan.
- **Columna «Listas para empezar» del tablero «Release Slayer»** (BO, tablero 42, carriles por prioridad). No se puede leer la configuración del tablero con el MCP; esta receta sale de comparar tarjetas (2026-12-21):

  ```jql
  project = BO AND status in (10088, 10097, 10115, 10195) AND cf[10316] is not EMPTY ORDER BY priority DESC, Rank ASC
  ```

  - Estados «Lista para hacer», por id porque los nombres llevan caracteres invisibles: `10088` [US], `10097` [B], `10115` [T], `10195` [TD].
  - `cf[10316]` contiene los ids de ticket de Zendesk vinculados (uno o varios, separados por comas) y `cf[10283]` el número de tickets. Así se distinguen las tarjetas de SAT de las tareas y subtareas internas, que comparten esos estados. Aparece en varios tipos (Asistencia usuario, Incidencia de usuario, Tarea, Tarea Definición), así que no se filtra por `issuetype`.
  - Hipótesis sin confirmar: que el filtro real del tablero sea ese campo. Se comprobó contra 6 tarjetas vistas en el tablero y se descartaron BO-14102 y BO-11121, que están en [T] sin ticket de Zendesk y no aparecen en la columna. Si el número de tarjetas no cuadra con el tablero, pide el JQL de «Configuración del tablero → General».
  - Pide solo los `fields` que necesites: sin ellos, 100 incidencias ocupan más de 300 KB.
- `search_entity("subscriptions", …)` con filtro por relación `{"products":{"productId":…}}` y `price` funciona. Un `$or` con varias de esas condiciones devuelve 500 (2026-12-21): lanza una consulta por plan. `fields` no impide que se expandan `business` y `products`: usa `limit` bajo.
- `logs.py` recorta los cuerpos de los webhooks de Stripe. Para leer campos de uno concreto (`billing_reason`, `price.id`, `description`): `gcloud logging read '<filtro> AND textPayload:"evt_…"' --project=billin-pro --limit=1 --format='value(textPayload)'` a un fichero, y `grep -oE` de los campos (2026-12-21).
- Una sesión (`--sesion`) que aparece en la ventana puede ser de otro negocio: comprueba el `owner` de sus eventos antes de atribuírsela al ticket (2026-12-21).
- **Backoffice en los logs:** las peticiones `/admin/*` de gofrera van al contenedor `omelete`, no a `tortilla`, y ese contenedor registra **también el SQL** (`[query] update "subscription" set …`, `insert into "asset" (…) values (…)`, con valores). Sirve para reconstruir qué escribió el backoffice y con qué fechas. Busca con `resource.labels.container_name="omelete" AND textPayload:"/admin/<entidad>/<uuid>"`. `logs.py` no lo ve si no pasas `--contenedor omelete`. El SQL trae datos personales de otras tablas: no lo copies (2026-12-22).
- Saber si alguien cambió una suscripción desde el backoffice: `textPayload:"/admin/subscriptions/<uuid>"` desde la fecha sospechosa (solo GET = solo consultas). Compara con su `updatedAt` (2026-12-22).
- `search_entity subscriptions` con `$or` de `{"id":{"$in":…}}` y `{"business":{"$in":…}}` funcionó. El `$or` que falla es el de filtros por relación `products` (2026-12-22).
- `search_entity assets {"businessId":{"$in":[…]}}` o `{"providerId":{"$in":["sub_…"]}}` con `fields` sin `product` devuelve filas pequeñas: así se revisa un lote de negocios de una vez (2026-12-22).
- `gcloud logging read` con `timestamp>="2026-09-01"` y varios `OR` de texto en todos los contenedores tardó más de 5 minutos: lánzalo por días concretos (renovaciones) o en segundo plano (2026-12-22).
- En Bash, `> fichero` relativo se resolvió dentro de `repos/tortilla` (cwd heredado) y la regla lo bloqueó: redirige siempre a una ruta absoluta del scratchpad (2026-12-22).
- **Negocio emisor My Expenses** (`bb3ebc76-…`, las facturas de Billin a sus clientes): `find_documents` y `search_entity documents` con `owner` + `identifier` devuelven 500 (tabla demasiado grande). Con el uuid del documento, `get_document_timeline` funciona. El uuid sale del log `[CreateMyExpensesInvoiceUseCase]: Successfully created My Expenses invoice: <uuid>` (2026-12-22).
- Logs de consumidores (`tortilla-consumer-*`): `logs.py` no los ve. Usa `gcloud logging read 'resource.type="k8s_container" AND timestamp>=… AND (textPayload:"<Clase>" OR …)'` sin filtrar contenedor, en ventanas de minutos (2026-12-22).
- Fechas de una factura de Stripe (`created`, `finalized_at`, `attempt_count`, `next_payment_attempt`): lee el webhook completo con `gcloud … textPayload:"evt_…"` y `grep -oE`. `logs.py` recorta el cuerpo antes de esos campos (2026-12-22).
- Medir cobros fallidos de Stripe por día: `logs.py --texto "invoice.payment_failed" --limit 3000`, un día por proceso en paralelo, y contar los `"object":{"id":"in_…"` distintos (unos 200 al día en dic. 2026; incluye reintentos) (2026-12-22).
- Tickets de QA con relojes de pruebas de Stripe (`[DEV/STA/PROD]`): esos datos no están en producción. Para confirmar el mecanismo, busca un caso real equivalente en los logs de producción (2026-12-22).
- **Historia del saldo de un cliente de Stripe:** saca el `cus_…` de un webhook de la suscripción y busca `container_name="tortilla" AND textPayload:"/stripe/hooks" AND textPayload:"cus_…"` en tramos de 8 días, 6 en paralelo (3 meses en 54 s). Mira `starting_balance`/`ending_balance` en las facturas y `previous_attributes.balance` en `customer.updated`. El saldo actual no está en `gofrera-mcp` (2026-12-28).
- `gcloud logging read` por texto sin `container_name`, o con un texto que no aparece, puede pasar de 80 s incluso en ventanas de pocos días: pon siempre el contenedor y trocea (2026-12-28).
- Capturas de Stripe de SAT: la lista de facturas y la de suscripciones no enseñan el saldo del cliente. Pide la sección del saldo (2026-12-28).
- **Cuentas bancarias:** `search_entity accounting-accounts {"owner"}` con `includeDeleted` da `isAutomaticConnected`, `lastSync`, `lastImportDate` y `bankName`. Con `{"bankName","lastSync":{"$gte"}}` se ve si un banco funciona para otros clientes. Trae el IBAN: no lo copies (2026-12-29).
- La conexión con el proveedor (tabla de `bank-connections`) no está en `gofrera-mcp`: sus uuid salen del cuerpo de `POST /bank-connections/product` en los logs (2026-12-29).
- Historial de cargas y conexiones de una cuenta en 4 meses: `gcloud logging read` por su uuid y las rutas `bank-transactions/load` y `bank-connection`, en tramos de 5 días y 6 en paralelo (2026-12-29).
- Retención: el 2026-12-29 seguían disponibles logs de `tortilla` del 2026-08-27 (unas 17 semanas) (2026-12-29).
- En zsh, `grep --include=*.ts` sin comillas falla con `no matches found`: escribe `'--include=*.ts'` (2026-12-29).
- `POST /bank-connections/widget-session` no lleva el negocio: saca antes las sesiones del cliente con `/auth/<negocio>` y filtra por ellas (2026-12-29).
- Antes de concluir que «un banco no se puede conectar» porque no hay altas recientes, calcula su peso en las altas totales: con un 2–3 %, un mes a cero es normal. `createdAt` tampoco vale para cuentas manuales convertidas (2026-12-29).
- **Importaciones bancarias:** busca `textPayload:"getTransactions"` además de la línea HTTP: trae la petición al proveedor y su respuesta real, con `longCode` y `debugId`. La respuesta correcta incluye movimientos y saldos: no la copies (2026-12-30).
- `search_entity bank-transactions` por `owner` o `accountingAccount` devolvió 500 en un negocio con cuatro cuentas (2026-12-30).
- Todas las cargas bancarias de 4 meses (11.000 líneas): tramos de 4 días, 8 en paralelo (2026-12-30).
- `find_business {vatNumber}` es coincidencia exacta: `B…` no encuentra `ESB…`. Prueba con y sin `ES`, y `find_user {email: "<dominio>"}` para ver los demás usuarios del despacho (2026-12-30).
- Packs de una gestoría por su uuid: `search_entity license-packs {"owner": {"id": "<negocio>"}}` funcionó; `{"owner": "<negocio>"}` con `fields` devolvió 500 (2026-12-30).
- Vencimientos de un partner: `search_entity assets {"tenant", "provider": "external", "endDate": {"$gte", "$lte"}}` con `fields` sin `product` da filas pequeñas (2026-12-30).
- Renovaciones de partners: `gcloud logging read` en `pantumaca` con `textPayload:"PUT /v1/subscriptions/"`, en tramos de 3 días en paralelo (unas 270 líneas en 20 días) (2026-12-30).
- `timeout` no existe en esta máquina (macOS): limita el tiempo desde Python con `subprocess.run(timeout=…)` (2026-12-30).

## Código (`repos/`) y pruebas de gofre

- Desde el 2026-12-30 `repos/tortilla` y `repos/gofre` están en la rama `origin/hotfix/batch-from-X-Y-Z` vigente de cada repo y, si no existe, en el tag desplegado; `repos/BASE.txt` (lo escribe `scripts/sync-repos.sh`) da tag desplegado, base y commit. Si la base es la rama, el código de producción de un fichero se lee con `git -C repos/<repo> show <tag>:<ruta>` y las diferencias con `git -C repos/<repo> diff <tag>..HEAD -- <ruta>`. Los fixes de incidencias parten de esa base, no de `development`.
- Si no hay `repos/BASE.txt` (sincronización anterior al cambio), compara `git -C repos/gofre describe --tags` con `billin-pro/gofre-pro/helmfile.yaml` de `~/Documents/continuous-delivery`. El 2026-12-30 `repos/gofre` estaba en v1.289.2 y producción en v1.292.0: el texto del ticket no aparecía. Si un literal no sale, `scripts/sync-repos.sh`, o clonar el remoto en el scratchpad (`git clone --bare --filter=blob:none --reference <repo local>`) (2026-12-30).
- Los commits de una historia pueden llevar otra clave: los de BO-17651 van como BO-16751, que en Jira es otra tarea. Busca por literal (`git log -S`), no por clave (2026-12-30).
- Tickets de tipo «Error» abiertos por QA (sin email ni negocio): son de interfaz. Salta los pasos de datos y logs (2026-12-30).
- Ejecutar un spec de gofre: los scripts `test` están desactivados y `vitest` no está instalado. Funciona `jest` con una configuración temporal en el scratchpad: `modulePaths: ['<rootDir>/src']`, entorno `jsdom` y un transform que pase `typescript.transpileModule` y luego `babel-jest`. Con `createMemoryRouter` hay que definir `TextEncoder` y `Request`. Dentro de `jest.mock` no uses JSX (2026-12-30).
- `searchJiraIssuesUsingJql` devuelve el JSON completo aunque se pidan pocos `fields` (112 KB con 39 incidencias): queda en fichero, extráelo con un script (2026-12-30).
- Si `repos/gofre` va por detrás de producción, mira antes si el tag ya está en local (`git tag --sort=-v:refname`): `git archive <tag> src package.json | tar x -C <scratchpad>` da la versión exacta en segundos, sin sincronizar ni clonar (2026-12-30).
- Al ejecutar `jest` con un transform propio, usa `--no-cache`: si cambias el transform, jest sigue sirviendo el resultado anterior. `import.meta.env` hay que sustituirlo en el transform (2026-12-30).
- `searchJiraIssuesUsingJql` con `summary ~ "recargo equivalencia"` encuentra los tickets hermanos; los de una misma revisión de QA tienen claves consecutivas (2026-12-30).
- Quién escribe los valores por defecto se ve en logs: `--texto "default-values/quote-business"`. Cuerpo con solo `taxRegime` y `hasSalesEqualizationTax`: lo copia una factura; con `templateId`: lo guarda un presupuesto; con `showReference`: Personalización. Un día entero, por horas y 6 en paralelo, tarda pocos minutos (2026-12-30).
- Probar secuencias de documentos en gofre: renderiza los hooks reales con `react-dom` y un almacén en memoria en lugar de `updateDefaultValues`. `@testing-library/react` no está instalado. Ejemplo en `informes/BO-18252/tests-propuestos/` (2026-12-30).
- Un test de un solo documento no basta para descartar un fallo de valores por defecto: en BO-18253 presupuestos y proformas «sí heredaban», y en BO-18252 fallaban por lo hecho antes de la primera factura (2026-12-30).
