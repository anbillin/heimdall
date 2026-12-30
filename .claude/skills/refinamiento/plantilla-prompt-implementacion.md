<!--
Instrucciones para quien rellena la plantilla (no forman parte del prompt; bórralas):
- El lector es una sesión nueva de Claude Code sin nada de este contexto. Puede no tener acceso
  a Jira ni a Figma: todo lo que necesite debe estar aquí, incluidos los textos literales y la
  descripción de cada pantalla. No remitas a los informes salvo como lectura opcional.
- Las líneas de código son del commit de development indicado; pueden haberse movido.
- Si la tarea toca tortilla y gofre, un prompt por repo. En ambos, el mismo contrato de API,
  copiado literal, y el orden (qué repo va primero).
- Decisiones de Producto ya tomadas van en "Decisiones tomadas". Las que siguen abiertas van en
  "Supuestos abiertos" para que la sesión las confirme antes de escribir código.
- Si quedan preguntas bloqueantes, deja el aviso de la primera línea; si no, bórralo.
-->

> ⚠️ Quedan preguntas bloqueantes sin responder (<Pn, Pn>). No uses este prompt hasta resolverlas.

# Implementar <CLAVE>: <título corto> (<repo>)

Trabaja en el repositorio `<ruta del repo, p. ej. ~/Documents/gofre>`. Crea una rama `feat/<CLAVE>-<descripcion-corta>` a partir de `origin/development`.

## Objetivo

Dos o tres frases: qué podrá hacer el usuario y para qué.

## Criterios de aceptación

Lista numerada, reescrita sin ambigüedad y con las respuestas de Producto ya incorporadas. Solo los que afectan a este repo; los del otro repo, en una línea de contexto.

## Diseño

Pantalla a pantalla: qué se muestra, textos literales, estados (vacío, carga, error, parcial, límite). Enlace a Figma: <url> (úsalo si tienes acceso; si no, esta descripción es la referencia).

## Código existente

Referencias en development `<commit>`; localiza el equivalente actual antes de editar.

- **Análogo a seguir**: `ruta/fichero:líneas` — qué hace y qué se copia de él.
- **A reutilizar**: `ruta/fichero:líneas` — …
- **A modificar**: `ruta/fichero:líneas` — …

## Contrato de API

Método, ruta, cuerpo, respuesta y errores. <Existe ya | lo crea el prompt de tortilla | créalo tú>.

## Qué hay que hacer

Pasos en orden, cada uno un commit. Las pruebas van con el paso que cubren.

1. …

## Decisiones tomadas

- <decisión> (Producto, <fecha>) / (equipo técnico).

## Supuestos abiertos

Confírmamelos antes de escribir código:

- <supuesto>: opciones y cuál recomienda el análisis.

## Pruebas

- Tipo de test que usa el repo para el análogo (`ruta del test de ejemplo`) y casos a cubrir.
- Los tests existentes del módulo siguen pasando.
- Casos límite: …

## Fuera de alcance

- …

## Forma de trabajar

- Sigue las convenciones del repositorio (lee su `CLAUDE.md` / `AGENTS.md`).
- No hagas push ni abras PR sin que te lo pida.
- Si necesitas información que no está aquí o en el código, pregúntame.
- Es código de producto: el resultado requiere revisión humana conforme a la Policy interna sobre IA y las instrucciones de R&D; si añades una dependencia, indícalo para verificar su licencia.

Lectura opcional con el detalle del análisis: `<ruta absoluta de refinamientos/<CLAVE>/03-implementacion.md>`.
