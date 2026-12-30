<!--
Instrucciones (bórralas): el lector es QA. Sin rutas de código, nombres de clases ni jerga interna:
describe lo que se hace y lo que se ve en pantalla. Los casos que dependan de una pregunta abierta
llevan [SUPUESTO Pn] y se revisan en la segunda pasada.
-->

# <CLAVE>: <título> — plan de pruebas

Tarea: <enlace a Jira> · Diseño: <enlace a Figma> · Versión del plan: <fecha> (<primera pasada | con respuestas de Producto>)

## Qué se prueba

Dos o tres frases sobre la funcionalidad y dónde se encuentra en la aplicación.

## Preparación

- **Negocios necesarios**: tipo de configuración fiscal de cada uno y por qué.
- **Usuarios y roles**: …
- **Datos**: documentos que hay que tener creados (cuántos, de qué tipo, en qué estado).

## Casos por criterio de aceptación

| ID | CA | Dado | Cuando | Entonces |
|---|---|---|---|---|
| T1 | CA1 | … | … | … |

## Casos límite

Detectados en el análisis y no cubiertos por los criterios: límites exactos (máximo, máximo + 1), selección mixta, lista vacía, fallo a mitad, doble clic, recarga, vuelta atrás, dos pestañas.

| ID | Situación | Resultado esperado |
|---|---|---|
| L1 | … | … o «Pendiente de Producto (Pn)» |

## Regresión

Funcionalidades existentes que comparten pantalla o comportamiento y hay que volver a probar, con qué comprobar en cada una.

## Segmentos y plataformas

| Dónde | Qué debe ocurrir |
|---|---|
| Negocio BAI | … |
| Negocio Verifactu | … |
| Negocio No BAI | … |
| Gestor | … |
| Mobile | … |

## Pendiente de definir

Casos que no se pueden cerrar hasta que Producto responda (Pn).
