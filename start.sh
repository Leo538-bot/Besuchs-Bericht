#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
args=()
case "${1:-}" in
  app) ;;
  llm|voll) args+=(--profile "$1");;
  sprache) args+=(--profile sprache);;
  *) echo "Start: bash start.sh app | llm | sprache | voll"; exit 2;;
esac
docker compose version >/dev/null
docker info >/dev/null
if [[ $1 == llm || $1 == voll ]]; then bash modell-laden.sh; fi
if ! docker image inspect besuchsbericht:0.2.0 >/dev/null 2>&1; then
  if [[ -f besuchsbericht-0.2.0.tar.gz ]]; then
    docker load -i besuchsbericht-0.2.0.tar.gz
  else
    docker compose build bericht
  fi
fi
docker compose "${args[@]}" up -d
