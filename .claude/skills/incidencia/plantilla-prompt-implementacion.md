<!--
Instrucciones para quien rellena la plantilla (no forman parte del prompt; bórralas):
- El lector es una sesión nueva de Claude Code sin nada de este contexto y sin acceso a producción.
  Todo lo que necesite debe estar aquí: no remitas a "el informe" salvo como lectura opcional.
- Sin datos personales: solo uuid, identificadores de documento y rutas de código.
- Un prompt por repositorio. La base sale de `repos/BASE.txt`: la rama `hotfix/batch-from-X-Y-Z` del repo o, si no tiene,
  el tag desplegado. Nunca `development`. Deja solo la variante de «Rama» que corresponda y borra la otra.
- Las líneas de código son las de esa base; indica la base y su commit.
- Distingue lo comprobado de lo que es hipótesis. Si el mecanismo no está reproducido, el primer paso del prompt es reproducirlo.
- Las decisiones de producto sin tomar van en "Decisiones pendientes", para que la sesión las pregunte antes de escribir código.
-->

# Implementar el fix de <CLAVE>: <título corto>

Trabaja en el repositorio `<ruta del repo, p. ej. ~/Documents/tortilla>`. En producción está desplegado `<tag desplegado>`.

<!-- Variante A: el repo tiene rama de hotfixes -->
Rama: haz `git fetch origin` y crea `fix/<CLAVE>-<descripcion-corta>` a partir de `origin/hotfix/batch-from-<X-Y-Z>`, la rama que agrupa los hotfixes sobre producción. El PR irá contra esa rama, no contra `development`.

<!-- Variante B: el repo no tiene rama de hotfixes -->
Rama: haz `git fetch origin --tags` y crea `fix/<CLAVE>-<descripcion-corta>` a partir del tag `<tag desplegado>`. No existe rama de hotfixes para ese tag: no partas de `development`.

## Problema

Dos o tres frases: qué hace el usuario, qué debería pasar y qué pasa. Sin jerga interna innecesaria.

## Qué se sabe

Comprobado (con logs y datos de producción, que tú no puedes consultar):

- …

Hipótesis sobre el mecanismo (sin reproducir):

- …

## Dónde está el código

Rutas con líneas en `<base: origin/hotfix/batch-from-X-Y-Z o tag desplegado>` (`<commit>`, <fecha>); si la rama ha avanzado, localiza el equivalente antes de editar.

- `ruta/fichero.ts:líneas` — qué hace y por qué importa.

## Qué hay que hacer

1. **Reproducir primero.** Escribe el test que falla con el código actual: <descripción precisa del test, tipo (integración/unitario) y por qué ese tipo>. Si no consigues que falle, para y dímelo: la hipótesis puede ser incorrecta.
2. **Cambio principal:** <qué cambiar y el resultado esperado; el diff orientativo si ayuda>.
3. **Cambios secundarios** (si los hay), cada uno como commit separado.

## Decisiones pendientes

Pregúntamelas antes de escribir código:

- <decisión>: opciones y cuál recomienda la investigación.
- <solo en la variante B> Rama destino del PR: no hay rama `hotfix/batch-from-<X-Y-Z>` para `<tag desplegado>`. Opciones: crearla desde el tag y abrir el PR contra ella, u otra rama que me indiques.

## Criterios de aceptación

- El test nuevo falla antes del cambio y pasa después (<n> ejecuciones seguidas si el fallo es intermitente).
- Los tests existentes del módulo siguen pasando.
- <comportamiento observable concreto>.

## Fuera de alcance

- No corrijas datos de producción ni escribas migraciones de datos: la corrección va por otro cauce.
- <otros límites>.

## Forma de trabajar

- Sigue las convenciones del repositorio (lee su `CLAUDE.md` / `AGENTS.md`).
- No hagas push ni abras PR sin que te lo pida.
- Si necesitas información que no está aquí o en el código, pregúntame.
- Es código de producto: el resultado requiere revisión humana conforme a la Policy interna sobre IA y las instrucciones de R&D; si añades una dependencia, indícalo para verificar su licencia.

Lectura opcional con el detalle de la investigación: `<ruta absoluta de informes/<CLAVE>/informe.md>`.
