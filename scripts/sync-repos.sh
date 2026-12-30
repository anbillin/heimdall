#!/usr/bin/env bash
# Prepara en repos/ el código que leen las skills /incidencia y /refinamiento, como git worktrees:
#   repos/tortilla              base de hotfixes de producción (ver abajo)   [/incidencia]
#   repos/gofre                 base de hotfixes de producción (ver abajo)   [/incidencia]
#   repos/tortilla-dev          origin/development                           [/refinamiento]
#   repos/gofre-dev             origin/development                           [/refinamiento]
#   repos/tortilla-gofrera-mcp  rama feat/gofrera-mcp (servidor MCP de datos)
#
# Base de hotfixes de cada repo, por este orden:
#   1. la rama origin/hotfix/batch-from-X-Y-Z de versión más alta que sea igual o posterior
#      al tag desplegado (los lotes de hotfixes parten del tag de producción o de uno pendiente);
#   2. el tag desplegado según continuous-delivery;
#   3. origin/development, si el tag no existe en el repo.
# Lo elegido queda anotado en repos/BASE.txt, que es lo que leen las skills.
#
# No toca las ramas ni los cambios de tus checkouts de trabajo.
#
# Uso: scripts/sync-repos.sh [--sin-npm]
set -euo pipefail

RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
REPOS="${HEIMDALL_REPOS:-$RAIZ/repos}"
TORTILLA_SRC="${TORTILLA_SRC:-$HOME/Documents/tortilla}"
GOFRE_SRC="${GOFRE_SRC:-$HOME/Documents/gofre}"
CD_SRC="${CD_SRC:-$HOME/Documents/continuous-delivery}"
RAMA_GOFRERA_MCP="${RAMA_GOFRERA_MCP:-origin/feat/gofrera-mcp}"
RAMA_POR_DEFECTO="${RAMA_POR_DEFECTO:-origin/development}"
SIN_NPM=0
[ "${1:-}" = "--sin-npm" ] && SIN_NPM=1

aviso() { printf 'AVISO: %s\n' "$*" >&2; }

# Versión desplegada según continuous-delivery (se lee de origin, sin tocar el checkout).
version_desplegada() { # $1 = ruta del helmfile dentro de continuous-delivery
  local contenido
  if ! contenido="$(git -C "$CD_SRC" show "origin/HEAD:$1" 2>/dev/null)"; then
    aviso "no pude leer $1 de origin; uso la copia local (puede estar anticuada)"
    contenido="$(cat "$CD_SRC/$1" 2>/dev/null || true)"
  fi
  printf '%s\n' "$contenido" | sed -n 's/^ *version: *\(v[0-9][0-9.]*\).*/\1/p' | head -1
}

# Crea o mueve un worktree a un ref, siempre en detached HEAD.
worktree() { # $1 = repo origen, $2 = destino, $3 = ref
  local origen="$1" destino="$2" ref="$3"
  # Sin hooks: el post-checkout de los repos (recetario sync) instala artefactos de
  # desarrollo y falla en ramas antiguas; estos worktrees son solo de consulta.
  if [ -e "$destino/.git" ]; then
    git -C "$destino" -c core.hooksPath=/dev/null checkout -q --detach "$ref"
  else
    git -C "$origen" -c core.hooksPath=/dev/null worktree add -q --detach "$destino" "$ref"
  fi
  printf '%-28s %s (%s)\n' "$(basename "$destino")" "$ref" "$(git -C "$destino" log -1 --format='%h %cs')"
}

# Rama de hotfixes vigente: la origin/hotfix/batch-from-X-Y-Z de versión más alta que no sea
# anterior al tag desplegado. Sin salida si no hay ninguna o si no se conoce el tag.
rama_hotfix() { # $1 = repo, $2 = versión desplegada (vX.Y.Z)
  git -C "$1" for-each-ref --format='%(refname:short)' 'refs/remotes/origin/hotfix/batch-from-*' |
    awk -v min="${2#v}" '
      function clave(a, b, c) { return a * 1e12 + b * 1e6 + c }
      BEGIN {
        if (split(min, m, ".") != 3) exit
        minimo = clave(m[1], m[2], m[3]); mejor = -1
      }
      {
        v = $0; sub(/^.*\/batch-from-/, "", v)
        if (v !~ /^[0-9]+-[0-9]+-[0-9]+$/) next
        split(v, p, "-"); k = clave(p[1], p[2], p[3])
        if (k >= minimo && k > mejor) { mejor = k; rama = $0 }
      }
      END { if (rama != "") print rama }'
}

elegir_ref() { # $1 = repo, $2 = versión desplegada
  local hotfix
  hotfix="$(rama_hotfix "$1" "$2")"
  if [ -n "$hotfix" ]; then
    printf '%s' "$hotfix"
  elif [ -n "$2" ] && git -C "$1" rev-parse -q --verify "refs/tags/$2" >/dev/null; then
    printf '%s' "$2"
  else
    [ -n "$2" ] && aviso "el tag $2 no existe en $(basename "$1"); uso $RAMA_POR_DEFECTO"
    printf '%s' "$RAMA_POR_DEFECTO"
  fi
}

anotar_base() { # $1 = nombre, $2 = versión desplegada, $3 = base elegida
  printf '%-9s desplegado=%s base=%s commit=%s\n' "$1" "${2:-desconocido}" "$3" \
    "$(git -C "$REPOS/$1" log -1 --format='%h fecha_commit=%cs')" >> "$REPOS/BASE.txt"
}

mkdir -p "$REPOS"
for repo in "$TORTILLA_SRC" "$GOFRE_SRC" "$CD_SRC"; do
  if ! git -C "$repo" rev-parse --git-dir >/dev/null 2>&1; then
    echo "ERROR: no puedo leer el repositorio $repo (¿ruta o permisos?). No se ha cambiado nada." >&2
    exit 1
  fi
done
for repo in "$TORTILLA_SRC" "$GOFRE_SRC" "$CD_SRC"; do
  git -C "$repo" fetch -q --prune --tags origin || aviso "no pude actualizar $(basename "$repo") (¿sin red?)"
done

V_TORTILLA="$(version_desplegada billin-pro/tortilla-pro/helmfile.yaml)"
V_GOFRE="$(version_desplegada billin-pro/gofre-pro/helmfile.yaml)"
BASE_TORTILLA="$(elegir_ref "$TORTILLA_SRC" "$V_TORTILLA")"
BASE_GOFRE="$(elegir_ref "$GOFRE_SRC" "$V_GOFRE")"

worktree "$TORTILLA_SRC" "$REPOS/tortilla" "$BASE_TORTILLA"
worktree "$GOFRE_SRC" "$REPOS/gofre" "$BASE_GOFRE"
worktree "$TORTILLA_SRC" "$REPOS/tortilla-dev" "$RAMA_POR_DEFECTO"
worktree "$GOFRE_SRC" "$REPOS/gofre-dev" "$RAMA_POR_DEFECTO"
worktree "$TORTILLA_SRC" "$REPOS/tortilla-gofrera-mcp" "$RAMA_GOFRERA_MCP"

# Qué hay en repos/tortilla y repos/gofre: lo leen la skill /incidencia y sus plantillas.
printf '# Generado por scripts/sync-repos.sh el %s. No editar.\n' "$(date -u +%Y-%m-%dT%H:%MZ)" > "$REPOS/BASE.txt"
anotar_base tortilla "$V_TORTILLA" "$BASE_TORTILLA"
anotar_base gofre "$V_GOFRE" "$BASE_GOFRE"

# Dependencias de gofrera-mcp: se reutilizan las del checkout de trabajo de tortilla
# (contienen todo lo que la rama necesita). `npm ci` aquí falla sin yarn instalado.
MODULOS="$REPOS/tortilla-gofrera-mcp/node_modules"
if [ ! -e "$MODULOS" ]; then
  if [ -d "$TORTILLA_SRC/node_modules/@modelcontextprotocol/sdk" ]; then
    ln -s "$TORTILLA_SRC/node_modules" "$MODULOS"
    echo "node_modules de gofrera-mcp enlazado a $TORTILLA_SRC/node_modules"
  elif [ "$SIN_NPM" -eq 0 ]; then
    echo "Instalando dependencias de gofrera-mcp (npm ci, tarda unos minutos)…"
    (cd "$REPOS/tortilla-gofrera-mcp" && npm ci --no-audit --no-fund)
  fi
fi
echo "Listo."
