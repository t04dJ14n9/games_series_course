#!/bin/sh
set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
REPOSITORY_ROOT=$(CDPATH= cd -- "$SCRIPT_DIR/../../../.." && pwd)
BUILD_DIR=${GAMES106_QEM_BUILD_DIR:-/tmp/games106-qem-acceptance-build}

cmake -S "$SCRIPT_DIR" -B "$BUILD_DIR" \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_POLICY_VERSION_MINIMUM=3.5 \
  -DASSIMP_WARNINGS_AS_ERRORS=OFF
cmake --build "$BUILD_DIR" --target GAMES106-HW5 --parallel 4

cd "$REPOSITORY_ROOT"
GAMES106_QEM_BINARY="$BUILD_DIR/GAMES106-HW5" \
  uv run --with pytest pytest assignments/games106/tests/test_hw3_original_qem.py -q
