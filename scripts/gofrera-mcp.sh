#!/usr/bin/env bash
# Lanza gofrera-mcp (solo lectura sobre la API admin de tortilla) por stdio.
#   scripts/gofrera-mcp.sh <dev|support|production>          servidor MCP
#   scripts/gofrera-mcp.sh <dev|support|production> login    inicio de sesión con Google
# stdout queda reservado para JSON-RPC: aquí todo aviso va a stderr.
set -euo pipefail

RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
ENTORNO="${1:?uso: gofrera-mcp.sh <dev|support|production> [login]}"
ACCION="${2:-servidor}"
REPO="$RAIZ/repos/tortilla-gofrera-mcp"
CONFIG="$RAIZ/config/gofrera-$ENTORNO.env"

if [ ! -d "$REPO/node_modules" ]; then
  echo "Falta $REPO o sus dependencias: ejecuta scripts/sync-repos.sh" >&2
  exit 1
fi
if [ -f "$CONFIG" ]; then
  set -a
  # shellcheck disable=SC1090
  . "$CONFIG"
  set +a
fi

export GOFRERA_MCP_ENV="$ENTORNO"
export TS_NODE_TRANSPILE_ONLY=true
cd "$REPO"
case "$ACCION" in
  login) exec node -r ts-node/register -r tsconfig-paths/register apps/gofrera-mcp/src/login.ts --env "$ENTORNO" ;;
  servidor) exec node -r ts-node/register -r tsconfig-paths/register apps/gofrera-mcp/src/main.ts ;;
  *) echo "Acción desconocida: $ACCION" >&2; exit 1 ;;
esac
