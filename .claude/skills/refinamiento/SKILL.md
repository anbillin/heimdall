---
name: refinamiento
description: Prepara el refinamiento de una tarea de Jira de Producto (historia con alcance, criterios de aceptación y enlaces a Figma) cruzándola con el diseño y con el código de tortilla y gofre en development, y escribe el resumen de lo solicitado, el resumen ejecutivo, el informe de implementación con subtareas y estimación, el plan de pruebas para QA, las preguntas para Producto y el prompt de implementación. Úsala cuando el usuario pida refinar, analizar o preparar una tarea, historia o funcionalidad nueva a partir de una clave de Jira, o incorporar las respuestas de Producto a un refinamiento ya hecho.
argument-hint: <CLAVE-JIRA | texto de la tarea> [respuestas de Producto]
---

# Preparar el refinamiento de una tarea

Entrada: `$ARGUMENTS` (clave de Jira o texto de la tarea pegado; opcionalmente, respuestas de Producto).

Trabajas en solo lectura sobre Jira y `repos/`. El objetivo es que el equipo llegue al refinamiento sabiendo qué se pide, qué implica en el código y qué hay que preguntar a Producto, y que salga con un prompt listo para implementar.

## Modo

- Si **no existe** `refinamientos/<CLAVE>/preguntas-producto.md` → **primera pasada**.
- Si **existe** → **segunda pasada** (incorporar respuestas). Si el usuario no ha traído respuestas ni las ha escrito en el fichero, pregúntale si quiere rehacer el análisis desde cero o solo actualizarlo.

Si no hay clave, usa la fecha y un nombre corto como carpeta.

## Primera pasada

### 1. Leer la tarea

- Con clave: `getJiraIssue` del MCP `atlassian`, con comentarios y tareas enlazadas (lee también las enlazadas que la tarea cite como referencia). Si el MCP no responde, pide al usuario que pegue título y descripción.
- La descripción sigue la plantilla de Producto: 1) Contexto, 2) Enlaces / Diseño, 3) Alcance (qué entra / qué queda fuera), 4) Criterios de aceptación, 5) Impacto / condicionantes (casillas), 6) Pendiente por resolver.
- Anota lo que falta: secciones vacías, «qué queda fuera» sin rellenar, casillas de impacto sin marcar (sin marcar no significa «no aplica»: es una pregunta), textos tipo «PENDIENTE DEFINIR».
- Si la tarea trae credenciales o datos personales de clientes, no los copies: avisa para que se retiren.

### 2. Conocimiento acumulado

Lee `conocimiento/INDICE.md` y la nota de `sistema/` del área afectada antes de abrir código. Es un punto de partida: lo que vayas a afirmar se comprueba contra el código de development.

### 3. Diseño

- Si hay enlace de Figma, léelo con el MCP `figma` (contexto de diseño y captura del nodo enlazado; recorre los frames del flujo, no solo el primero).
- Si el MCP no está autorizado, falla o el enlace no es accesible: pide al usuario que pegue capturas de los frames con `AskUserQuestion` y espera. Si responde que no las tiene, sigue y deja escrito en `01-solicitud.md` que el diseño no se ha revisado.
- Compara pantalla a pantalla con los criterios de aceptación y anota:
  - lo que el diseño muestra y el texto no menciona (botones, filtros, textos, columnas);
  - lo que el texto pide y el diseño no muestra;
  - estados sin diseñar: vacío, carga, error, resultado parcial, límite alcanzado, sin permisos;
  - textos literales (para i18n) y diferencias con los del texto de la tarea.

### 4. Código

Usa `repos/tortilla-dev` y `repos/gofre-dev` (worktrees de `origin/development`). Anota el commit de cada uno (`git -C repos/tortilla-dev log -1 --format='%h %cs'`) y cítalo en los informes. Si no existen, pide al usuario `scripts/sync-repos.sh` y espera. No uses `repos/tortilla` ni `repos/gofre` (versión desplegada) salvo para comparar.

Lee antes `CLAUDE.md` / `AGENTS.md` (y `CodeConventions.md` en gofre) de cada repo: condicionan la propuesta.

Qué buscar:

- **El análogo que la tarea cita** («igual que el envío múltiple»): síguelo de extremo a extremo — pantalla, estado y selección, llamada a la API, controlador, caso de uso, entidades, eventos. Es la plantilla del desarrollo y la fuente de la mayoría de preguntas: todo lo que el análogo hace y la tarea no dice si copiar.
- **El flujo unitario que se va a ampliar** (p. ej. emitir un borrador): validaciones, efectos secundarios (numeración, envíos, eventos, firma fiscal), transaccionalidad, qué puede fallar y qué devuelve.
- **Condicionantes**: límites existentes y dónde se definen, permisos y roles, feature flags, ramas por segmento fiscal (BAI / Verifactu / No BAI) y por tipo de usuario (gestores).
- **Otros consumidores**: si mobile u otros clientes usan los mismos endpoints o componentes.
- **Pruebas existentes** del análogo: qué tipo de test usa cada repo para esto.

Si la tarea toca los dos repos, lanza dos agentes `Explore` en paralelo (uno por repo) con las preguntas concretas, y después abre tú los ficheros clave para comprobar cada `fichero:línea` que vayas a citar.

### 5. Extraer las preguntas

Recorre esta lista; cada punto que no esté resuelto por la tarea, el diseño o el código es una pregunta:

1. Valores marcados como pendientes en la tarea.
2. Casillas de impacto sin marcar: segmentos, roles, mobile, límites, tracking.
3. Criterios que se contradicen entre sí, con el alcance o con el diseño.
4. Fallo parcial: qué pasa si parte del lote falla; qué ve el usuario; si se puede reintentar sin duplicar.
5. Concurrencia: doble clic, dos pestañas, otro usuario modificando lo mismo.
6. Volumen: límites, paginación, duración del proceso, síncrono o en segundo plano.
7. Orden y numeración cuando el resultado depende del orden de proceso.
8. Efectos secundarios del flujo unitario que al hacerse en lote cambian (envíos, notificaciones, firma fiscal).
9. Permisos: quién ve la opción y qué pasa si no puede ejecutar parte.
10. Segmentos excluidos: qué ven (opción oculta, deshabilitada, mensaje).
11. Navegación: a dónde vuelve el usuario, qué pasa al recargar o al ir atrás.
12. Textos, plurales e idiomas.
13. Qué hace el análogo que la tarea no dice si copiar.
14. Datos existentes o migraciones.

Cada pregunta lleva: qué la motiva (CA, frame o `fichero:línea`), opciones, tu recomendación y el supuesto con el que sigues mientras no haya respuesta. Clasifícalas en **bloqueantes** (no se puede empezar sin respuesta), **condicionan el diseño** (cambian subtareas o estimación) y **menores**. No rellenes: una pregunta que ya responde el código no es una pregunta.

### 6. Preguntar al usuario

Solo lo que el equipo técnico puede decidir y cambia el análisis (p. ej. enfoque síncrono frente a cola, reutilizar o duplicar un componente). Una sola tanda con `AskUserQuestion`, con tu recomendación primero. Las preguntas de Producto no se hacen aquí: van a `preguntas-producto.md` con su supuesto.

### 7. Entregables

Escribe en `refinamientos/<CLAVE>/`, cada uno siguiendo su plantilla de esta skill:

| Fichero | Plantilla | Lector |
|---|---|---|
| `01-solicitud.md` | `plantilla-solicitud.md` | Equipo: qué se pide |
| `02-resumen-ejecutivo.md` | `plantilla-resumen-ejecutivo.md` | Quien decide: qué hay que hacer, en poco |
| `03-implementacion.md` | `plantilla-implementacion.md` | Desarrolladores |
| `04-plan-pruebas.md` | `plantilla-plan-pruebas.md` | QA (sin jerga de código) |
| `05-prompt-implementacion.md` | `plantilla-prompt-implementacion.md` | Sesión nueva de Claude Code |
| `preguntas-producto.md` | `plantilla-preguntas.md` | Producto, en el refinamiento |

- Si la tarea toca tortilla y gofre, escribe un prompt por repo: `05-prompt-implementacion-tortilla.md` y `05-prompt-implementacion-gofre.md`, indicando el orden y el contrato de API que comparten.
- Donde dependas de una pregunta sin responder, escribe `[SUPUESTO Pn]` junto a la afirmación, con el mismo número que en `preguntas-producto.md`.
- Si hay preguntas bloqueantes, dilo en la primera línea del prompt de implementación: no debe usarse hasta resolverlas.

### 8. Retrospectiva

Añade a `conocimiento/sistema/<área>.md` lo que hayas tenido que averiguar leyendo código y servirá la próxima vez (flujo, entidades, límites, dónde vive cada cosa), con `fichero:línea` y commit de development, sin datos personales. Crea el fichero si el área es nueva y actualiza `conocimiento/INDICE.md`. No anotes lo que solo sirve para esta tarea.

### 9. Cierre

En el chat: resumen de cinco líneas, las preguntas bloqueantes, las rutas de los ficheros y una línea con lo añadido al conocimiento.

## Segunda pasada: incorporar respuestas

1. Recoge las respuestas: de `$ARGUMENTS`, del texto pegado o de la columna «Respuesta» de `preguntas-producto.md`. Si una respuesta es ambigua, pregunta al usuario antes de aplicarla.
2. Vuelve a leer la tarea en Jira: si la descripción o los comentarios han cambiado desde la primera pasada, trátalo como respuestas adicionales y dilo.
3. Comprueba si development ha avanzado respecto al commit anotado en `03-implementacion.md` en los ficheros citados (`git -C repos/<repo>-dev log <commit>..HEAD -- <rutas>`); si ha cambiado, revisa las referencias.
4. En `preguntas-producto.md`: registra respuesta y fecha, y mueve la pregunta a «Resueltas».
5. En los demás entregables: sustituye cada `[SUPUESTO Pn]` respondido por la decisión. Si la respuesta contradice el supuesto, rehaz lo afectado (cambios, subtareas, estimación, casos de prueba, prompt), no solo la etiqueta.
6. Si una respuesta abre preguntas nuevas, añádelas con numeración correlativa.
7. Cierra con: qué cambió en cada fichero, qué sigue abierto y si el prompt de implementación ya puede usarse.

## Reglas

- Solo lectura: nada de escrituras en Jira ni en `repos/`. No crees subtareas en Jira: el desglose se entrega en el informe.
- Hechos, inferencias e hipótesis separados. Cada hecho sobre el código, con `fichero:línea`. La estimación es siempre una inferencia que valida el equipo.
- No inventes rutas, campos, endpoints ni textos de diseño: si no lo has leído, dilo.
- Sin credenciales ni datos personales en los ficheros.
- No evalúes el trabajo de personas (autores de código o de la tarea): describe el código y la tarea.

## Si una fuente falla

- `atlassian` sin autorizar: pide que peguen la tarea.
- `figma` sin autorizar (`/mcp` para autorizarlo) o sin acceso al fichero: pide capturas.
- Faltan `repos/*-dev`: pide `scripts/sync-repos.sh`.
