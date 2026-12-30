# <CLAVE>: <título> — informe de implementación

Analizado contra development: tortilla `<commit>`, gofre `<commit>` (<fecha>). Las referencias `fichero:línea` son de esos commits.

## Cómo funciona hoy

### Funcionalidad análoga: <nombre>

Recorrido de extremo a extremo con `fichero:línea`: pantalla y selección → llamada → controlador → caso de uso → entidades y eventos. Qué límites aplica y dónde se definen.

### Flujo unitario: <nombre>

Validaciones, efectos secundarios, transaccionalidad, errores posibles y qué devuelve.

## Propuesta

Enfoque en un párrafo y por qué (frente a la alternativa descartada, en una línea).

### gofre

Por cada cambio: qué, dónde (`fichero:línea` o ruta nueva siguiendo la convención de `<ejemplo existente>`), qué se reutiliza.

### tortilla

Igual. Incluye el contrato de API (método, ruta, cuerpo, respuesta, errores) si hay endpoint nuevo o modificado.

### Modelo de datos y migraciones

Cambios, o «Sin cambios».

## Condicionantes

| Aspecto | Situación | Fuente |
|---|---|---|
| Segmentos (BAI / Verifactu / No BAI / gestores) | … | `fichero:línea` o Pn |
| Roles y permisos | … | |
| Mobile y otros consumidores | … | |
| Límites y rendimiento | … | |
| Tracking | … | |
| Feature flag / despliegue | … | |

## Subtareas

| # | Repo | Subtarea | Depende de | Tamaño | Qué condiciona el tamaño |
|---|---|---|---|---|---|
| 1 | tortilla | … | — | S/M/L | … |

Tamaño: estimación orientativa (inferencia) a validar por el equipo. Orden sugerido y qué puede ir en paralelo.

## Riesgos técnicos

Cada uno con cómo detectarlo pronto.

## Hechos, inferencias e hipótesis

- **Hechos** (leídos en el código): …
- **Inferencias**: …
- **Hipótesis** (con cómo confirmarlas): …
- **Supuestos pendientes de Producto**: `[SUPUESTO Pn]` … → ver `preguntas-producto.md`.

## No comprobado

Lo que no se ha podido leer o verificar.

---
Código de producto: la implementación requiere revisión humana conforme a la Policy interna sobre IA y las instrucciones de R&D, y verificación de licencias si se añaden dependencias.
