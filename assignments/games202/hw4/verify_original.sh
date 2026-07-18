#!/usr/bin/env bash
set -euo pipefail

homework_root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
course_root="$(cd "$homework_root/.." && pwd)"
source_root="$homework_root/kulla-conty/lut-gen"
scratch="$(mktemp -d "${TMPDIR:-/tmp}/games202-lut.XXXXXX")"
trap 'rm -rf "$scratch"' EXIT

cmake -S "$source_root" -B "$scratch/build" -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build "$scratch/build" --parallel

for run in first second; do
  mkdir -p "$scratch/$run/mc" "$scratch/$run/is"
  (
    cd "$scratch/$run/mc"
    "$scratch/build/lut-Emu-MC"
    "$scratch/build/lut-Eavg-MC"
  )
  (
    cd "$scratch/$run/is"
    "$scratch/build/lut-Emu-IS"
    "$scratch/build/lut-Eavg-IS"
  )
done

cmp "$scratch/first/mc/GGX_E_MC_LUT.png" "$scratch/second/mc/GGX_E_MC_LUT.png"
cmp "$scratch/first/mc/GGX_Eavg_LUT.png" "$scratch/second/mc/GGX_Eavg_LUT.png"
cmp "$scratch/first/is/GGX_E_LUT.png" "$scratch/second/is/GGX_E_LUT.png"
cmp "$scratch/first/is/GGX_Eavg_LUT.png" "$scratch/second/is/GGX_Eavg_LUT.png"
cmp "$scratch/first/mc/GGX_E_MC_LUT.png" "$homework_root/original-smoke/GGX_E_MC_LUT.png"
cmp "$scratch/first/mc/GGX_Eavg_LUT.png" "$homework_root/original-smoke/GGX_Eavg_MC_LUT.png"

is_directional_hash="$(shasum -a 256 "$scratch/first/is/GGX_E_LUT.png" | awk '{print $1}')"
is_average_hash="$(shasum -a 256 "$scratch/first/is/GGX_Eavg_LUT.png" | awk '{print $1}')"
test "$is_directional_hash" = "b5c3d215362b4cad311690b16f4d2f48e0309a00ba6f7d1511495c05d316aeb4"
test "$is_average_hash" = "41bf72f2ae9ae7629c29167e5b25eb905bc394ce99bfab8212a321bc22281455"

bash "$course_root/verify_browser_evidence.sh" hw4
echo "PASS hw4: clean LUT build, deterministic MC/IS integration, WebGL evidence"
