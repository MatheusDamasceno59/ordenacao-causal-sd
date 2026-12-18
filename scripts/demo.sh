#!/bin/sh
# O analisador depende do término normal dos três nós. Não interromper
# o projeto quando o primeiro nó sair, nem perder o código do analisador.
set -eu
export HOST_UID="$(id -u)" HOST_GID="$(id -g)"
mkdir -p logs resultados
docker compose build p1
trap 'docker compose logs --no-color || true' EXIT
docker compose up --no-build --pull never --force-recreate -d
analyzer=$(docker compose ps --all --quiet analisador)
test -n "$analyzer" || { echo "Analisador ausente" >&2; exit 1; }
status=$(docker wait "$analyzer")
exit "$status"
