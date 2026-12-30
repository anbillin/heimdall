---
name: incidencia
description: Investiga una incidencia de usuario a partir de su ticket de Jira (o del texto pegado) cruzando datos de producción, logs de Cloud Logging y el código de tortilla y gofre, y escribe el informe de diagnóstico, la respuesta sugerida para SAT, la propuesta de fix y la corrección de datos propuesta. Úsala cuando el usuario pida investigar, diagnosticar o analizar una incidencia, un ticket de SAT o una clave de Jira, o retomar una incidencia ya investigada con una duda o una novedad.
argument-hint: <CLAVE-JIRA | texto del ticket> [duda o novedad]
---

# Investigar una incidencia

Entrada: `$ARGUMENTS` (clave de Jira, o el texto del ticket pegado; opcionalmente, una duda o una novedad sobre una incidencia ya investigada).

Trabajas en solo lectura. El usuario está presente y conoce el producto: cuando te falte información, pregúntale en lugar de suponer (ver "Cuándo preguntar").

## Modo

- Si **no existe** `informes/<CLAVE>/informe.md` → **primera pasada**: pasos 1 a 9.
- Si **existe** → **segunda pasada** (ver "Segunda pasada: retomar una incidencia"). No se repite la investigación.
- Si existe y el usuario pide de forma expresa rehacerla desde cero, haz la primera pasada; antes de sobrescribir, renombra los entregables anteriores con el sufijo `-anterior-<AAAA-MM-DD>` y anótalo en `seguimiento.md`.

Sin clave de Jira, la carpeta es la fecha y un nombre corto: para retomarla, busca en `informes/` la que corresponda y, si hay duda, pregunta cuál.

## Cuándo preguntar

Pregunta con `AskUserQuestion` (o en texto si no está disponible) y espera la respuesta cuando:

- Falta un dato para seguir y no está en el ticket ni en las fuentes: email, negocio, identificador de documento, fecha u hora aproximada de la operación.
- Hay varias lecturas posibles y elegir mal cambia la investigación: cuál de varios negocios, cuál de varios documentos con el mismo identificador, qué operación exacta hizo el usuario.
- No sabes cuál es el comportamiento esperado del producto: si lo que describe el ticket es un fallo o está hecho así a propósito.
- La propuesta depende de una decisión de producto o de negocio (p. ej. "todo o nada" frente a éxito parcial).
- Necesitas algo que solo el usuario puede aportar: una captura, un export de logs, un acceso.

Cómo preguntar:

- Antes, agota lo que puedas consultar tú: no preguntes lo que está en los datos, los logs o el código.
- Agrupa las dudas en una sola tanda, con opciones concretas y tu recomendación primero. Cada pregunta debe entenderse sola.
- Mientras esperas no hay nada que avanzar a ciegas: no rellenes el hueco con una suposición. Si el usuario responde "no lo sé", sigue con la opción más probable y déjalo escrito como supuesto en el informe.
- Las dudas que no bloquean (alcance, confirmaciones deseables) no se preguntan a mitad: van al informe como hipótesis con su forma de confirmarlas.

## 1. Leer el ticket

- Con clave de Jira: léelo con el MCP `atlassian` (`getJiraIssue`). Si el MCP no está autorizado, pide al usuario que pegue título y descripción.
- Extrae: email del usuario, NIF si viene, identificadores de documento (p. ej. `GM21`), fechas u horas mencionadas, qué esperaba el usuario y qué ocurrió, y cualquier prueba que SAT repitiera durante la llamada (suele generar una segunda tanda de logs).
- Las capturas son adjuntos de Zendesk y no se descargan. Si el texto no basta para entender el síntoma, pide que las peguen.
- Si no hay email ni NIF ni otro dato que permita encontrar el negocio, pregúntalo y espera.

## 2. Resolver las entidades (MCP `gofrera-pro`)

1. `find_user` por email → usuario y sus negocios.
2. Si hay varios negocios, decide cuál es: por NIF o nombre fiscal del ticket, o buscando los identificadores de documento en cada uno. Anota cuál elegiste y por qué. Si los datos no lo deciden, pregunta al usuario.
3. `find_documents` (o `find_invoices` si el negocio firma con Verifactu) por identificador dentro del negocio. Guarda uuid, estado, importes y `createdAt` / `updatedAt`.
4. Trae las entidades relacionadas con el síntoma: pagos (`search_entity` sobre `payments`), contacto, serie, suscripción, envíos (`get_document_timeline`). Usa `list_admin_entities` si no sabes cómo se llama una entidad.

## 3. Contrastar el síntoma con los datos

Antes de ir a los logs, comprueba si el estado guardado ya muestra el problema: campos que deberían ir juntos y no cuadran, registros duplicados, importes que no suman, estados imposibles. Anótalo como hecho, con la consulta usada.

## 4. Fijar la ventana temporal

Sale de los `createdAt` / `updatedAt` de las entidades implicadas, con ±5 minutos. Convierte a UTC. La fecha del ticket solo sirve de límite superior. Si hubo reintento durante la llamada de SAT, habrá una segunda ventana: búscala en las fechas de los registros duplicados.

## 5. Logs

```bash
python3 scripts/logs.py --ids <uuids> --desde <UTC> --hasta <UTC>
```

- Empieza por los uuid de documentos y pagos; añade el negocio solo si hace falta (genera mucho ruido).
- Con el `sessionId` que aparezca, amplía: `--sesion <id>` en la misma ventana, para ver qué hizo el usuario antes y después.
- Mira en este orden: respuestas ≥400, líneas `!! NO ESCRITO en BBDD`, eventos que faltan o sobran respecto a lo esperado, orden y milisegundos de los eventos, logs del caso de uso.
- Que no haya `ERROR` no significa que no haya fallo.
- Si no hay entradas, comprueba la ventana y los uuid antes de concluir que los logs han caducado por retención.
- Guarda siempre en `informes/<CLAVE>/` la salida de las consultas que sustentan el informe (`logs-<qué>.txt`, con el comando en la primera línea): al retomar la incidencia los logs pueden haber caducado.

## 6. Código

Las incidencias son sobre producción y los fixes se agrupan en ramas `hotfix/batch-from-X-Y-Z` que parten del tag desplegado (o de uno pendiente de subir). Por eso `repos/tortilla` y `repos/gofre` están, cada uno, en su rama de hotfixes vigente y, si no la hay, en el tag desplegado. Esa es la **base** del análisis y del prompt de implementación.

- Antes de abrir código lee `repos/BASE.txt`: da por repo el tag desplegado, la base y su commit. Si falta o su fecha de generación no es de hoy, pide al usuario `scripts/sync-repos.sh` y espera. Anota los tres datos de cada repo: van en el informe y en el prompt.
- Las referencias `fichero:línea` son de la base.
- Si la base es una rama de hotfixes, lo que vio el usuario es el tag desplegado, no la rama. Para cada fichero implicado comprueba `git -C repos/<repo> diff <tag desplegado>..HEAD -- <rutas>`:
  - sin diferencias: el código es el de producción;
  - con diferencias: lee la versión de producción con `git -C repos/<repo> show <tag desplegado>:<ruta>`, razona el fallo sobre ella y di de forma destacada en el informe si el lote ya lo corrige, lo cambia o solo mueve líneas. Un fix ya incluido en el lote no se propone otra vez.
- En `repos/tortilla`: localiza el controlador de la ruta vista en los logs y sigue el caso de uso hasta la escritura en base de datos y la emisión del evento. Busca por el texto literal de los logs.
- En `repos/gofre`: localiza la pantalla y qué campo usa para mostrar lo que el usuario ve mal.
- Explica el mecanismo con `fichero:línea`. Comprueba con el código cada cosa que afirmes; lo que no puedas comprobar va como hipótesis.
- Pregúntate qué validaciones deberían haber impedido el estado final y por qué no lo hicieron.
- `repos/` refleja lo desplegado hoy (más el lote de hotfixes). Si la incidencia es antigua, mira con `git -C repos/tortilla log` si el código implicado ha cambiado desde entonces.

## 7. Conocimiento acumulado

Se usa desde el principio, no al llegar aquí:

- **Nada más leer el ticket (paso 1)**, lee `conocimiento/INDICE.md`.
  - Si el síntoma coincide con un patrón, abre su fichero y comprueba primero sus señales. Coincidir en el síntoma no basta: el patrón se confirma con las señales en datos y logs de este ticket.
  - Si el patrón figura como `corregido en vX.Y.Z` y la incidencia ocurrió con esa versión o una posterior, dilo de forma destacada: el fix no cubre el caso o hay una regresión.
  - Abre la nota de `sistema/` del área afectada antes de leer código, y `herramientas.md` antes de consultar.
- Las notas son un punto de partida, no una fuente: comprueba contra el código actual lo que vayas a afirmar en el informe.

## 8. Entregables

Escribe en `informes/<CLAVE>/` (si no hay clave, usa la fecha y un nombre corto):

- `informe.md`, siguiendo `plantilla-informe.md` de esta skill. La sección «Notas para retomar» es obligatoria: es lo que permite una segunda pasada sin repetir trabajo.
- `respuesta-sat.md`: texto breve y no técnico que SAT pueda adaptar. Qué ha pasado, si sus datos están bien, qué puede hacer mientras tanto y qué no debe hacer (p. ej. no repetir la operación). Sin prometer fechas ni dar por confirmada una hipótesis.
- `prompt-implementacion.md`: el prompt para pegar en una sesión nueva de Claude Code que implemente el fix propuesto, siguiendo `plantilla-prompt-implementacion.md` de esta skill. Esa sesión no tendrá este contexto ni acceso a producción: el prompt debe bastarse solo. Escríbelo solo si hay un fix de código que proponer; si la causa no está en el código o no está determinada, no lo crees y dilo en el resumen. La rama del fix parte de la base del repo (`repos/BASE.txt`): la rama `hotfix/batch-from-X-Y-Z` o, si no existe, el tag desplegado; nunca de `development`. Si el fix toca tortilla y gofre, escribe uno por repo (`prompt-implementacion-tortilla.md` y `prompt-implementacion-gofre.md`): cada uno tiene su base.

## 9. Retrospectiva: actualizar el conocimiento

Antes de dar la investigación por terminada, deja escrito lo aprendido. Sin datos personales, con `fichero:línea` y versión (base y tag desplegado de `repos/BASE.txt`) en lo que hable de código, y marcando lo no comprobado como hipótesis.

1. **Patrón** (`conocimiento/patrones/`):
   - Si el ticket coincide con uno existente: añade la clave a `tickets`, una línea al historial, y cualquier señal nueva. Actualiza el estado si ha cambiado.
   - Si es un fallo nuevo con causa identificada o hipótesis sólida: crea un fichero con la misma estructura que los existentes.
   - Si no se llegó a ninguna causa, no crees patrón.
2. **Sistema** (`conocimiento/sistema/<área>.md`): añade lo que hayas tenido que averiguar leyendo código y que servirá la próxima vez: entidades, campos que deben cuadrar, flujo, qué muestra cada pantalla, eventos. Corrige lo que hayas encontrado desfasado. Crea el fichero si el área es nueva.
3. **Herramientas** (`conocimiento/herramientas.md`): consultas que funcionaron a la primera y, sobre todo, lo que falló o hubo que rodear, con la fecha.
4. **Correcciones del usuario**: si el usuario te corrigió o aportó algo que no estaba en ninguna fuente, anótalo donde corresponda.
5. Actualiza `conocimiento/INDICE.md` (una línea por entrada).

Pregúntate tres cosas para decidir qué anotar: qué busqué en vano, qué habría acortado esta investigación de haberlo sabido al empezar, y qué supuse que resultó falso. No anotes lo que ya está en el informe y solo sirve para este ticket.

Si una señal se ha visto ya en dos tickets y se puede detectar de forma mecánica, propón al usuario añadirla como detector a `scripts/logs.py` en lugar de dejarla como nota.

Termina con un resumen de cinco líneas en el chat, las rutas de los ficheros y una línea con lo que has añadido al conocimiento.

## Segunda pasada: retomar una incidencia

La entrada es la clave más una duda o una novedad (en `$ARGUMENTS` o en el texto pegado). Si solo viene la clave, sigue hasta el paso 2 y, si no aparece nada nuevo, pregunta al usuario qué quiere retomar.

1. **Recarga el contexto.** Lee todo `informes/<CLAVE>/`: `informe.md`, `seguimiento.md` si existe, `respuesta-sat.md`, los prompts de implementación y los logs guardados. Abre el patrón de `conocimiento/patrones/` que cite la clave y su estado actual. Los informes anteriores a esta sección no tienen «Notas para retomar»: usa «Consultas utilizadas» y los logs guardados.
2. **Mira qué ha cambiado desde el informe:**
   - Jira: vuelve a leer el ticket. Los comentarios o cambios de estado posteriores a la fecha del informe (o de la última entrada de `seguimiento.md`) son novedades, aunque el usuario no las mencione; dilo.
   - Código: compara `repos/BASE.txt` con la tabla «Código analizado». Si la base o el tag desplegado han cambiado, comprueba los ficheros citados (`git -C repos/<repo> log <commit del informe>..HEAD -- <rutas>`). Si `BASE.txt` no es de hoy y la entrada exige mirar código, pide `scripts/sync-repos.sh`.
3. **Clasifica la entrada** y actúa según el caso. Si no está claro cuál es, pregunta.
   - **Duda** (el usuario quiere entender o comprobar algo): respóndela en el chat desde lo ya investigado, separando hechos, inferencias e hipótesis. Consulta datos, logs o código solo si lo guardado no basta. No reescribas los entregables. Si la respuesta descubre un error u omisión en el informe, trátala a partir de ahí como novedad.
   - **Novedad** (dato nuevo de SAT o del cliente, otro afectado, el problema se repite, una hipótesis se confirma o se descarta, el fix se fusiona o se despliega, el fix no lo resuelve): investiga solo lo que la novedad cambia, con los pasos 2 a 6 que hagan falta, partiendo de los uuid, ventanas y `sessionId` de las notas. No repitas los caminos descartados salvo que la novedad los reabra; si los reabre, dilo.
4. **Si la novedad contradice el informe**, dilo de forma destacada antes de tocar nada: qué afirmaba, qué muestra la evidencia nueva y qué queda invalidado (causa, alcance, fix, corrección de datos, respuesta a SAT).
5. **Actualiza los entregables afectados** (solo con novedad):
   - `informe.md`: corrige las secciones afectadas; no añadas un apéndice que contradiga el cuerpo. Lo que deja de ser cierto se elimina del cuerpo y queda resumido en `seguimiento.md`. Mueve las hipótesis confirmadas a hechos, con su respaldo, y actualiza «Resumen rápido» y «Notas para retomar».
   - `respuesta-sat.md`: reescríbela si cambia lo que hay que decir al cliente. Si SAT ya pudo enviar la anterior, indica en el chat qué cambia respecto a ella.
   - `prompt-implementacion*.md`: rehazlo si cambian la causa, el fix o la base. Si el usuario ya pudo haberlo usado, avisa en el chat de qué cambia.
   - Logs nuevos: guárdalos en la carpeta.
6. **Escribe en `informes/<CLAVE>/seguimiento.md`** (créalo si no existe) una entrada fechada, la más reciente arriba, también para las dudas:

   ```markdown
   ## <AAAA-MM-DD> · duda | novedad · <título corto>

   - **Entrada:** qué se preguntó o qué novedad llegó, y de dónde (usuario, comentario de Jira, SAT).
   - **Qué se consultó:** consultas y comandos nuevos, o "nada: respondido desde el informe".
   - **Resultado:** la respuesta o el hallazgo, en dos o tres líneas, con hechos e hipótesis separados.
   - **Cambios:** ficheros actualizados y qué cambió en cada uno, o "ninguno".
   - **Sigue abierto:** lo pendiente y cómo cerrarlo.
   ```

7. **Conocimiento** (paso 9, solo lo que cambie): estado del patrón y una línea en su historial si la novedad lo mueve (`hipótesis` → `confirmado` → `fix en curso` → `corregido en vX.Y.Z`), señales nuevas, correcciones a `sistema/` y `herramientas.md`, e `INDICE.md`. Una duda resuelta sin hallazgos no toca el conocimiento.
8. **Cierra en el chat** con: la respuesta o el hallazgo, qué cambió en cada fichero (o que no cambió nada), qué sigue abierto y una línea con lo añadido al conocimiento.

## Reglas

- Solo lectura: nada de escrituras en producción, en Jira ni en `repos/`. La corrección de datos y el fix se proponen; no se ejecutan ni se aplican.
- Hechos, inferencias e hipótesis separados. Cada hecho, con su consulta o su `fichero:línea`. Cada hipótesis, con cómo confirmarla.
- Datos personales: en los ficheros usa uuid e identificadores de documento. No copies emails, NIF, nombres, teléfonos ni direcciones.
- Di con claridad lo que no has podido comprobar.

## Si una fuente falla

- `gofrera-pro` pide login o devuelve `not_allowed`: indica al usuario `scripts/gofrera-mcp.sh production login` (requiere pertenecer al grupo de backoffice) y espera. No uses `gofrera-support` como sustituto: sus datos no son los del cliente.
- `gcloud` sin sesión: pide `gcloud auth login`. Mientras, avanza con datos y código, y marca las conclusiones sobre logs como pendientes.
- Faltan `repos/` o `repos/BASE.txt`, o `BASE.txt` no es de hoy: pide `scripts/sync-repos.sh`.
- Si el usuario aporta un export de logs, analízalo con `--fichero`.
