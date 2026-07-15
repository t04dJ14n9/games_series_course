#!/usr/bin/env bash
set -euo pipefail

course_root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
vulkan_root="$course_root/vulkan"
evidence_root="$course_root/original-smoke"
scratch="$(mktemp -d /tmp/games106-macos.XXXXXX)"
trap 'rm -rf "$scratch"' EXIT

for tool in cmake ninja glslangValidator spirv-val uv; do
  command -v "$tool" >/dev/null || {
    echo "missing required tool: $tool" >&2
    exit 2
  }
done

test -f "$vulkan_root/external/glm/glm/glm.hpp" || {
  echo "vendored GLM 0.9.9.8 is missing" >&2
  exit 2
}

shader_count=0
while IFS= read -r shader; do
  if grep -q 'GL_NV_shading_rate_image' "$shader"; then
    continue
  fi
  relative="${shader#"$vulkan_root/data/homework/shaders/glsl/"}"
  output="$scratch/shaders/$relative.spv"
  mkdir -p "$(dirname "$output")"
  glslangValidator -V "$shader" -o "$output" >/dev/null
  spirv-val "$output"
  cmp "$output" "$shader.spv"
  shader_count=$((shader_count + 1))
done < <(find "$vulkan_root/data/homework/shaders/glsl" -type f \( -name '*.vert' -o -name '*.frag' \) | sort)
test "$shader_count" -eq 17

cmake -S "$vulkan_root" -B "$scratch/build" -G Ninja \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_POLICY_VERSION_MINIMUM=3.5 \
  -DVulkan_INCLUDE_DIR=/opt/homebrew/include \
  -DVulkan_LIBRARY=/opt/homebrew/lib/libvulkan.dylib
cmake --build "$scratch/build" \
  --target homework0 homework1 homework4 homework5 --parallel

icd="/opt/homebrew/opt/molten-vk/etc/vulkan/icd.d/MoltenVK_icd.json"
layers="/opt/homebrew/share/vulkan/explicit_layer.d"
validation_lib="/opt/homebrew/opt/vulkan-validationlayers/lib"
test -f "$icd"
test -d "$layers"

capture() {
  local label="$1"
  local binary="$2"
  local frame="$3"
  local variant="${4:-}"
  local pass

  for pass in first second; do
    local ppm="$scratch/$pass-$label.ppm"
    local log="$scratch/$pass-$label.log"
    local -a command=(
      env
      "DYLD_LIBRARY_PATH=$validation_lib"
      "VK_ICD_FILENAMES=$icd"
      "VK_LAYER_PATH=$layers"
    )
    if [[ -n "$variant" ]]; then
      command+=("GAMES106_SHADER_VARIANT=$variant")
    fi
    command+=(
      "$scratch/build/bin/$binary"
      --validation
      --benchmark
      --benchwarmup 0
      --benchruntime 60
      --benchmarkframes "$frame"
      --screenshot "$ppm"
      --screenshotframe "$frame"
    )
    "${command[@]}" >"$log" 2>&1
    test -s "$ppm"
    grep -q "Framebuffer captured: $ppm at frame $frame" "$log"
    if grep -E 'Validation Error|VUID-' "$log" >/dev/null; then
      cat "$log" >&2
      return 1
    fi
  done

  cmp "$scratch/first-$label.ppm" "$scratch/second-$label.ppm"
  uv run --python 3.12 --with pillow python -c \
    'from PIL import Image; import sys; image=Image.open(sys.argv[1]).convert("RGB"); image.save(sys.argv[2], format="PNG", optimize=False)' \
    "$scratch/first-$label.ppm" "$scratch/$label.png"
}

capture hw0 homework0 2
capture hw1-frame2 homework1 2
capture hw1-frame60 homework1 60
capture hw4 homework4 2
capture hw5-full homework5 2 0
capture hw5-fast10 homework5 2 1
capture hw5-fast20 homework5 2 2

CAPTURE_ROOT="$scratch" \
SHADER_ROOT="$vulkan_root/data/homework/shaders/glsl/homework5" \
uv run --python 3.12 --with numpy --with pillow python - <<'PY'
import hashlib
import json
import os
from pathlib import Path

import numpy as np
from PIL import Image

root = Path(os.environ["CAPTURE_ROOT"])
shader_root = Path(os.environ["SHADER_ROOT"])
names = (
    "hw0",
    "hw1-frame2",
    "hw1-frame60",
    "hw4",
    "hw5-full",
    "hw5-fast10",
    "hw5-fast20",
)
digests = {}
for name in names:
    path = root / f"{name}.png"
    pixels = np.asarray(Image.open(path).convert("RGB"))
    assert pixels.shape == (720, 1280, 3), (name, pixels.shape)
    assert float(np.std(pixels)) > 8.0, (name, float(np.std(pixels)))
    digests[name] = hashlib.sha256(path.read_bytes()).hexdigest()
assert digests["hw1-frame2"] != digests["hw1-frame60"]
assert len({digests["hw5-full"], digests["hw5-fast10"], digests["hw5-fast20"]}) == 3

frames = {
    variant: np.asarray(Image.open(root / f"hw5-{variant}.png").convert("RGB"), dtype=np.float64)
    / 255.0
    for variant in ("full", "fast10", "fast20")
}
reference = frames["full"]
reference_rms = float(np.sqrt(np.mean(reference * reference)))
relative_rmse = {
    variant: float(np.sqrt(np.mean((frames[variant] - reference) ** 2)) / reference_rms)
    for variant in ("fast10", "fast20")
}
assert relative_rmse["fast10"] < 0.06, relative_rmse
assert relative_rmse["fast20"] < 0.12, relative_rmse

metrics = {
    "quality_model": "moltenvk_captured_frame_v1",
    "metric": "all_pixel_rgb_relative_rmse",
    "capture_backend": "Vulkan via MoltenVK",
    "pixel_encoding": "8-bit RGB PNG",
    "reference": "hw5-full.png",
    "resolution": [1280, 720],
    "relative_rmse": {
        variant: round(value, 8) for variant, value in relative_rmse.items()
    },
    "thresholds": {"fast10": 0.06, "fast20": 0.12},
    "frame_sha256": {
        variant: digests[f"hw5-{variant}"] for variant in ("full", "fast10", "fast20")
    },
    "shader_source_sha256": {
        variant: hashlib.sha256(
            (shader_root / f"pbrtexture_{variant}.frag").read_bytes()
        ).hexdigest()
        for variant in ("full", "fast10", "fast20")
    },
    "shader_spirv_sha256": {
        variant: hashlib.sha256(
            (shader_root / f"pbrtexture_{variant}.frag.spv").read_bytes()
        ).hexdigest()
        for variant in ("full", "fast10", "fast20")
    },
}
(root / "hw5-frame-metrics.json").write_text(
    json.dumps(metrics, indent=2, sort_keys=True) + "\n", encoding="utf-8"
)
for name in names:
    print(f"{name} {digests[name]}")
print(
    "HW5 captured RGB relative RMSE "
    f"fast10={relative_rmse['fast10']:.8f} fast20={relative_rmse['fast20']:.8f}"
)
PY

names=(
  hw0
  hw1-frame2
  hw1-frame60
  hw4
  hw5-full
  hw5-fast10
  hw5-fast20
)
if [[ "${GAMES106_UPDATE_EVIDENCE:-0}" == "1" ]]; then
  mkdir -p "$evidence_root"
  for name in "${names[@]}"; do
    cp "$scratch/$name.png" "$evidence_root/$name.png"
    cp "$scratch/first-$name.log" "$evidence_root/$name.log"
  done
  cp "$scratch/hw5-frame-metrics.json" "$evidence_root/hw5-frame-metrics.json"
else
  for name in "${names[@]}"; do
    cmp "$scratch/$name.png" "$evidence_root/$name.png"
  done
  cmp "$scratch/hw5-frame-metrics.json" "$evidence_root/hw5-frame-metrics.json"
fi

echo "PASS games106 macOS: shaders=$shader_count captures=7 validation=clean"
