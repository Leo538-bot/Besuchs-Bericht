#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
die() { echo "$*" >&2; exit 1; }
[[ ! -e .env && ! -L .env ]] || die '.env existiert bereits. Bitte von Hand bearbeiten.'
ip=${1:-127.0.0.1}
if [[ $ip != 127.0.0.1 ]]; then
  [[ $ip =~ ^(10\.|192\.168\.|172\.(1[6-9]|2[0-9]|3[01])\.) && $ip =~ ^[0-9]{1,3}(\.[0-9]{1,3}){3}$ ]] || die "Private IPv4-Adresse des Servers angeben."
  ip -o -4 addr show | awk '{split($4, a, "/"); print a[1]}' | grep -Fx "$ip" >/dev/null || die 'Adresse ist auf diesem Server nicht eingerichtet.'
fi
gpus=$(nvidia-smi --query-gpu=name,uuid --format=csv,noheader)
mapfile -t ids < <(awk -F ', *' '$1 ~ /^(NVIDIA )?Quadro P2200$/ {print $2}' <<< "$gpus")
(( ${#ids[@]} == 1 )) || die 'Es muss genau eine Quadro P2200 sichtbar sein. Bitte nvidia-smi -L prüfen.'
[[ ${ids[0]} =~ ^GPU-[a-fA-F0-9-]{36}$ ]] || die 'Keine gültige GPU-UUID gefunden.'
(set -C; printf 'P2200_UUID=%s\nWHISPER_IP=%s\nWHISPER_PORT=9001\n' "${ids[0]}" "$ip" > .env)
echo "P2200 erkannt. Testadresse: http://$ip:9001/health"
echo 'Start: sudo docker compose up -d --build'
