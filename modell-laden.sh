#!/usr/bin/env bash
# Einmalige Beschaffung, unabhängig von der eigentlichen Anwendung.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p models
file=models/Qwen3-8B-Q4_K_M.gguf
sha=d98cdcbd03e17ce47681435b5150e34c1417f50b5c0019dd560e4882c5745785
url=https://huggingface.co/Qwen/Qwen3-8B-GGUF/resolve/7c41481f57cb95916b40956ab2f0b139b296d974/Qwen3-8B-Q4_K_M.gguf
verify() { printf '%s  %s\n' "$sha" "$1" | sha256sum --check; }
if [[ -f "$file" ]]; then verify "$file"; exit; fi
if [[ ! -e "$file.part" || $(stat -c %s "$file.part") -lt 5027783488 ]]; then
  curl --fail --location --proto '=https' --proto-redir '=https' --retry 3 --continue-at - --output "$file.part" "$url"
fi
verify "$file.part" || { echo "Prüfsumme falsch. .part prüfen und vor einem neuen Versuch umbenennen." >&2; exit 1; }
mv "$file.part" "$file"
