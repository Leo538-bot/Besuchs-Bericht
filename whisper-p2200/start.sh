#!/usr/bin/env bash
# Standalone: no parent project files or containers required.
set -euo pipefail
cd -- "$(dirname -- "$0")"
if (( $# > 1 )); then echo 'Aufruf: bash start.sh [LAN-IP]' >&2; exit 2; fi
docker compose version >/dev/null
docker info >/dev/null
if [[ ! -e .env ]]; then
  bash setup.sh "$@"
elif (( $# == 1 )) && ! grep -Fxq -- "WHISPER_IP=$1" .env; then
  echo 'Andere Adresse in .env. Bitte WHISPER_IP dort ändern und ohne Argument starten.' >&2
  exit 1
fi
dc() { docker compose --env-file .env -f compose.yaml -p whisper-p2200 "$@"; }
dc config --quiet
dc up -d --build whisper
echo 'Start angefordert. Modell beim ersten Aufruf ca. 874 MB. Fortschritt: sudo docker compose logs -f whisper'
dc port whisper 9000
