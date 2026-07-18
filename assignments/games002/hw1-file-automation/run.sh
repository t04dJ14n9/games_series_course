#!/usr/bin/env bash
set -euo pipefail
mkdir -p copied
for index in $(seq -w 0 99); do
  name="file${index}.txt"
  printf '%s\n' "$name" >"$name"
  cp "$name" copied/
done
