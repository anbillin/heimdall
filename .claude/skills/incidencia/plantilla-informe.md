# <CLAVE> · <título corto del problema>

## Resumen rápido

- **Qué pasa:** una frase, sin jerga.
- **Causa probable:** una frase, o "sin determinar".
- **Alcance:** solo este cliente / cualquiera que haga X / sin medir.
- **Gravedad:** alta, media o baja, y por qué.
- **Qué hacer primero:** la acción más urgente.

## Código analizado

Datos de `repos/BASE.txt`. La base es la rama de hotfixes del repo o, si no tiene, el tag desplegado.

| Repo | Desplegado en PROD | Base del análisis | Commit |
|---|---|---|---|
| tortilla | `vX.Y.Z` | `origin/hotfix/batch-from-X-Y-Z` o el tag | `<commit>` (<fecha>) |
| gofre | | | |

Si la base es una rama de hotfixes: si el código implicado difiere del desplegado (`git diff <tag>..HEAD -- <rutas>`) y en qué.

## Entidades implicadas

| Entidad | Identificador | uuid | Estado relevante |
|---|---|---|---|

Negocio elegido y por qué (si el usuario tiene varios).

## Evidencias

### Datos

Estado guardado que muestra el problema, con la consulta que lo obtuvo.

### Logs

Cronología en UTC con las líneas literales que importan (salida de `scripts/logs.py`). Indica también lo que se buscó y no apareció.

## Análisis

### Hechos

Cada uno con su respaldo: consulta, línea de log o `fichero:línea`.

### Hipótesis

Cada una con su grado de confianza y **cómo confirmarla**.

### Por qué no lo impidieron las validaciones

## Propuesta de fix

Rama base del fix por repo (la rama de hotfixes o, si no hay, el tag desplegado; en ese caso, rama destino del PR pendiente de decidir). Ficheros y líneas afectados en esa base, y el diff propuesto. **No aplicado.** Incluye cómo probarlo (caso que reproduce el fallo).

> Código de producto: antes de aplicarlo, revisión humana conforme a la Policy interna sobre IA y las instrucciones de R&D, y verificación de licencias open source si se añaden dependencias.

## Corrección de datos propuesta

Registros afectados (uuid), valor actual y valor propuesto, y en qué orden. **No ejecutada**: es una propuesta para revisión humana. Indica cómo ensayarla antes en el entorno de soporte y cómo comprobar el resultado.

## ¿Afecta a más clientes?

Consulta sugerida para medirlo (sin ejecutarla si es costosa) y qué resultado confirmaría el alcance.

## Consultas utilizadas

Herramientas MCP con sus parámetros y comandos de `scripts/logs.py`, para poder reproducir la investigación.

## Notas para retomar

Lo que necesita quien retome la incidencia para no repetir trabajo. Sin datos personales.

- **Fecha de la investigación** y fecha del último comentario de Jira leído.
- **Ventanas temporales** usadas (UTC) y de qué `createdAt` / `updatedAt` salen.
- **`sessionId`** encontrados y a qué operación corresponde cada uno.
- **Logs guardados:** ficheros de esta carpeta y qué contiene cada uno.
- **Caminos descartados:** qué se comprobó y no era, con la evidencia que lo descarta.
- **Sin comprobar:** lo que no se pudo consultar y por qué (fuente caída, sin acceso, retención).
- **Pendiente:** hipótesis por confirmar y qué novedad obligaría a revisar el informe.
