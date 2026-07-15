#!/usr/bin/env bash
set -euo pipefail

homework_root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
course_root="$(cd "$homework_root/.." && pwd)"
source_root="$homework_root/prt-precompute"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/games202-prt.XXXXXX")"
trap 'rm -rf "$scratch"' EXIT

cmake -S "$source_root" -B "$scratch/build" -G Ninja \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_POLICY_VERSION_MINIMUM=3.5
cmake --build "$scratch/build" --parallel

run_and_snapshot() {
  local label="$1"
  (
    cd "$source_root"
    "$scratch/build/nori" --headless scenes/prt.xml >"$scratch/$label.log" 2>&1
  )
  cp "$source_root/scenes/prt.png" "$scratch/$label-prt.png"
  cp "$source_root/scenes/cubemap/Indoor/light.txt" "$scratch/$label-light.txt"
  cp "$source_root/scenes/cubemap/Indoor/transport.txt" "$scratch/$label-transport.txt"
}

run_and_snapshot first
run_and_snapshot second
cmp "$scratch/first-prt.png" "$scratch/second-prt.png"
cmp "$scratch/first-light.txt" "$scratch/second-light.txt"
cmp "$scratch/first-transport.txt" "$scratch/second-transport.txt"
cmp "$scratch/first-prt.png" "$homework_root/original-smoke/prt-shadowed-indoor.png"

bash "$course_root/verify_browser_evidence.sh" hw2
echo "PASS hw2: clean Nori build, deterministic PRT records/render, WebGL evidence"
