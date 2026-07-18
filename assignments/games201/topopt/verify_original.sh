#!/usr/bin/env bash
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
SOURCE="$ROOT/assignments/games201/topopt/topopt.cpp"
HELPER="$ROOT/assignments/games201/topopt/verify_original_evidence.py"
OUTPUT_DIR="${GAMES201_VERIFY_OUTPUT_DIR:-$ROOT/assignments/_verification/games201/topopt-original}"
EVIDENCE_DIR="${GAMES201_VERIFY_EVIDENCE_DIR:-$ROOT/assignments/games201/verification}"
ITERATIONS="${GAMES201_VERIFY_ITERATIONS:-6}"
BINARY="$OUTPUT_DIR/topopt-original-x86_64"
BUILD_LOG="$EVIDENCE_DIR/topopt-x86_64-build.log"
RUNTIME_LOG="$EVIDENCE_DIR/topopt-x86_64-runtime.log"
RENDER="$EVIDENCE_DIR/topopt-x86_64-render.png"
VERIFICATION="$EVIDENCE_DIR/topopt-x86_64-verification.json"
mkdir -p "$OUTPUT_DIR" "$EVIDENCE_DIR"

if ! arch -x86_64 /usr/bin/true; then
  printf 'x86_64 execution is unavailable; install Rosetta before running this lane.\n' >&2
  exit 4
fi

{
  printf 'GAMES201 supplied TopOpt framework — x86_64 build evidence\n'
  printf 'host_arch: %s\n' "$(uname -m)"
  printf 'host_os: %s\n' "$(sw_vers -productVersion)"
  printf 'compiler:\n'
  xcrun clang++ --version
  printf 'command: xcrun clang++ -arch x86_64 -std=c++14 -O2 -pthread %s -o %s -framework Cocoa -framework ApplicationServices -lobjc\n' "$SOURCE" "$BINARY"
  xcrun clang++ -arch x86_64 -std=c++14 -O2 -pthread "$SOURCE" -o "$BINARY" \
    -framework Cocoa -framework ApplicationServices -lobjc
} >"$BUILD_LOG" 2>&1
build_status=$?
printf 'exit_status: %s\n' "$build_status" >>"$BUILD_LOG"
if [[ "$build_status" -ne 0 ]]; then
  exit "$build_status"
fi

{
  printf 'GAMES201 supplied TopOpt framework — Rosetta FEM/render evidence\n'
  printf 'command: arch -x86_64 %s --verify %s %s\n' "$BINARY" "$RENDER" "$ITERATIONS"
  arch -x86_64 "$BINARY" --verify "$RENDER" "$ITERATIONS"
} >"$RUNTIME_LOG" 2>&1
runtime_status=$?
printf 'exit_status: %s\n' "$runtime_status" >>"$RUNTIME_LOG"
if [[ "$runtime_status" -ne 0 ]]; then
  exit "$runtime_status"
fi

python3 "$HELPER" \
  --binary "$BINARY" \
  --build-log "$BUILD_LOG" \
  --runtime-log "$RUNTIME_LOG" \
  --render "$RENDER" \
  --output "$VERIFICATION" \
  --iterations "$ITERATIONS"
