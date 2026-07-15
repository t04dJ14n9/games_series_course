#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
homework="${1:-}"

case "$homework" in
  hw0) expected="fc54ad58ccee5b3c9b8e81a13b1a7632551c8c5b39e50a2bce6326544a18fca3"; shader_root="$root/hw0/webgl" ;;
  hw1) expected="5611f28e94d79f3643506b8fc25dcd88eec5248d6878cf41c11f16f7cb8f5fda"; shader_root="$root/hw1/webgl" ;;
  hw2) expected="046c0eb23c561c6e9d4c8364d607b1689decb9d2de1ac5be4b5a8b80493023fe"; shader_root="$root/hw2/viewer" ;;
  hw3) expected="087ce7bbf485f4597a97d518a9fa8f9a3c0a8f672dba527749283701d6953c43"; shader_root="$root/hw3/webgl" ;;
  hw4) expected="d2f97e0b9741679b6a17982b70ed28e17041d4965c1b409b75a0df17d5ad3343"; shader_root="$root/hw4/kulla-conty" ;;
  *) echo "usage: $0 {hw0|hw1|hw2|hw3|hw4}" >&2; exit 2 ;;
esac

command -v glslangValidator >/dev/null || {
  echo "glslangValidator is required (Homebrew: glslang)" >&2
  exit 2
}

capture="$root/browser-evidence/$homework.png"
actual="$(shasum -a 256 "$capture" | awk '{print $1}')"
test "$actual" = "$expected"
test "$(wc -c < "$capture")" -gt 10000

validated=0
while IFS= read -r shader; do
  case "$shader" in
    *Fragment*|*fragment*) stage=frag ;;
    *) stage=vert ;;
  esac
  glslangValidator -S "$stage" "$shader" >/dev/null
  validated=$((validated + 1))
done < <(find "$shader_root" -type f -name '*.glsl' | sort)

test "$validated" -gt 0
echo "PASS $homework: capture=$actual shaders=$validated"
