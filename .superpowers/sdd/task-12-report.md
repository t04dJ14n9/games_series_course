# Task 12 report — GAMES106 HW0–HW5

## Verdict and verification boundary

The immutable portable/source-integration suite passes **7/7**, and all
standalone remediation regressions bring the complete GAMES106 suite to
**25/25**. HW0, HW1, HW4, and HW5 build from a fresh directory and complete
validation-enabled, deterministic framebuffer captures through the Vulkan
loader and MoltenVK on an Apple M3 Pro. The supplied QEM/libigl framework also
builds cleanly; its headless path reaches the requested face count in all three
attribute modes on an appearance-bearing mesh.

HW2 is deliberately split: its content/motion selection and preceding-frame
feedback integration are portable/source-tested, and the original `homework2`
target compiles with AppleClang. Its Vulkan runtime remains
`external_platform_required` because MoltenVK does not expose
`VK_NV_shading_rate_image`. This is the only original backend in this task that
was not locally run.

The copied source trees are under `assignments/games106`; immutable source
archives under `raw/games-courses/assets/games106/repositories` were not edited.
The fixed `test_games106.py` boundary was restored after review; every new HW1,
HW2, QEM, SPIR-V-cost, reproduction-command, and framebuffer assertion lives in
a separate regression file.

## RED-to-GREEN evidence

The required initial run was:

```text
uv run --with pytest --with numpy --with pillow \
  pytest assignments/games106/tests/test_games106.py -q
7 failed
```

The failures were the expected missing oracle package, implementation tokens,
teaching notes, generator, and stored evidence. The fresh fixed run is:

```text
uv run --python 3.12 --with pytest --with numpy --with pillow \
  pytest assignments/games106/tests/test_games106.py -q
.......                                                                  [100%]
7 passed in 10.18s
```

Independent review produced three additional RED-to-GREEN cycles:

- HW2 initially failed **3/3** because its rate image was a static screen-space
  pattern; a synchronization regression then failed until real completed
  color/depth feedback was copied before presentation. Its focused **4/4** gate
  now requires a full-rate first frame, depth-reconstructed motion,
  conservative maxima, one-rung hysteresis, and recurring image transitions.
- HW5's first cost evidence failed because `operation_counts()` was authored
  data and the quality model covered only direct lighting. Costs are now
  derived from each optimized SPIR-V module, and a source-linked analytic model
  covers all documented shader stages.
- A final independent review compared actual MoltenVK pixels and found fast20
  at `0.15083078` relative RGB RMSE despite the analytic fixture passing. The
  fixture had pre-sampled IBL values and therefore missed coordinate/filter
  coupling; the variant had also introduced tangent handedness absent from the
  reference. A real-frame regression failed at 15.083078%, the unintended
  handedness change was removed, and the fresh result is 6.317374%. The same
  cycle caught and repaired an incomplete HW4 encoder command.

The current complete command and result are:

```text
PYTHONDONTWRITEBYTECODE=1 uv run --python 3.12 \
  --with pytest --with numpy --with pillow \
  pytest -q assignments/games106/tests
.........................                                                [100%]
25 passed
```

## Implemented source paths

### HW0 — Vulkan triangle

- Added an explicit `vkCreateInstance` loader probe, including the macOS
  portability-enumeration flag required by MoltenVK.
- Retained the real graphics-pipeline setup and changed the draw path to the
  requested three-vertex `vkCmdDraw` triangle.
- Added a pixel-center barycentric raster oracle for deterministic coverage and
  interpolation checks.

### HW1 — Buster Drone animation, PBR, and normal mapping

- Extended the copied glTF loader with indexed node TRS, parent/child world
  updates, animation samplers/channels, linear translation/scale interpolation,
  quaternion slerp, duration wrapping, and per-frame command-buffer rebuild.
- Loads vertex tangents plus base-color, normal, and metallic-roughness
  textures into per-material descriptor sets.
- Replaced the fragment path with tangent-space normal mapping and a glTF
  metallic-roughness Cook–Torrance BRDF.
- Recompiled `mesh.vert.spv` and `mesh.frag.spv` from the checked-in GLSL.

The fixed asset check observes 51 nodes, one animation, 99 channels, a
24.966667-second duration, and a deterministic midpoint pose delta of
`0.744078`.

### HW2 — conservative content/motion VRS

- Initializes the complete rate image to 1×1, so the first rendered frame is
  full-rate and contains no screen-coordinate bootstrap pattern.
- Records copies of the actual swapchain color and transfer-enabled depth
  attachment after the render pass and before presentation. The framework's
  queue completion makes those host-visible samples the preceding-frame input.
- Reconstructs world positions from depth with the rendered frame's inverse
  view-projection matrix, reprojects them with the preceding matrix, and takes
  conservative per-tile maxima of luminance gradient and camera-motion speed.
- Selects 1×1, 2×2, or 4×4; refinement is immediate and coarsening is limited
  to one rung per completed frame.
- Uploads every resulting map through explicit
  `SHADING_RATE_OPTIMAL_NV → TRANSFER_DST_OPTIMAL → SHADING_RATE_OPTIMAL_NV`
  barriers before the next recorded draw uses `vkCmdBindShadingRateImageNV`.
- The evidence scene contains 52 full-rate, 20 medium-rate, and 120 coarse-rate
  tiles, making all portable policy states visible.

### HW3 — three QEM modes

- Accumulates per-vertex plane quadrics and weighted boundary-plane quadrics.
- Recomputes deterministic edge candidates, evaluates endpoints/midpoint/the
  solved minimum, applies normal and UV attribute penalties by mode, and rejects
  non-collapsible, boundary-invalid, degenerate, or flipped contractions.
- Propagates the combined quadric and interpolated unit normal/UV through the
  half-edge collapse.
- Added `--headless <mesh> <position|normal|uv> <ratio>` to the supplied viewer
  executable so CI can exercise the original framework without replacing its
  interactive UI.

Portable evidence reduces a 144-face curved grid to 48 faces, retains the
source boundary, produces unique positive-area triangles, and preserves unit
normals/UV bounds in all modes.

### HW4 — ASTC cubemap

- Implemented a standards-compliant ASTC LDR void-extent block encoder and
  decoder plus a minimal KTX2 writer.
- Added `tools/encode_cubemap_astc.py`, which preserves the KTX1 cubemap's six
  faces and ten mip levels.
- The Vulkan source requests `textureCompressionASTC_LDR` and loads the
  generated cubemap as `VK_FORMAT_ASTC_4x4_UNORM_BLOCK`.

The checked asset changes from 8,388,736 bytes (RGBA8) to 2,097,448 bytes
(ASTC), a 25.0031% whole-file ratio including container headers. Evidence keeps
two corpora explicit: the fixed smooth **synthetic** image measures 38.306207 dB
RGB PSNR at the native 25% block-payload ratio, while the actual six-face,
ten-mip **Yokohama** cubemap measures 25.223660 dB aggregate RGB PSNR. The
compressed Yokohama KTX SHA-256 is
`8c23de1d1e62a4b1a5678a4153c52f50d3fd0bf5fa0da6efd7571f72e2fb7747`.
The physical encoding follows the [KTX 2 specification](https://registry.khronos.org/KTX/specs/2.0/ktxspec.v2.html),
the [Khronos Data Format specification](https://registry.khronos.org/DataFormat/specs/1.4/dataformat.1.4.html),
and the constant-block layout cross-checked against the
[Arm ASTC encoder source](https://chromium.googlesource.com/external/github.com/ARM-software/astc-encoder/+/refs/heads/main/Source/astcenc_symbolic_physical.cpp).

### HW5 — shader variants

- Built three independent fragment shaders and Vulkan pipelines: full,
  `fast10`, and `fast20`.
- `fast10` algebraically cancels the Schlick-GGX numerator/divisor pair,
  expands both fifth powers exactly into multiplies, and replaces two manual
  cubemap LOD fetches with one filtered `textureLod`.
- `fast20` also uses fourth-power Fresnel, a cheaper Reinhard tone map,
  asset-normalized tangents without redundant per-fragment normalization, and
  a square-root approximation to the usual 2.2 gamma transfer. Its
  denominator-2 Reinhard curve is calibrated against the reference output
  transfer without adding another SPIR-V operation.
- Added runtime UI selection and `GAMES106_SHADER_VARIANT=0|1|2` for repeatable
  benchmark selection.

The static evidence now compiles each actual GLSL module with
`glslangValidator -V -Os`, runs `spirv-opt -O`, and parses `spirv-dis` output.
The documented scalar-equivalent model weights arithmetic at 1 per lane,
division at 8, texture requests at 24, `Sqrt` at 8 per lane, `Pow` at 12 per
lane, and expands normalize/dot/cross/reflect/mix/matrix operations by their
component work. The final static result is `868 / 781 / 687` weighted units,
meeting the targets
with 10.023041% and 20.852535% reductions. Each evidence record includes source
and optimized-SPIR-V hashes, raw opcode counts, and category costs, so
hard-coded budgets fail the regression test. The fast20 source SHA-256 begins
`bba83a45`, and its optimized-SPIR-V SHA-256 begins `4257e5a4`. The recorded
totals use glslang 16.4.0 and SPIRV-Tools 2026.2; compiler-toolchain changes
require regenerating the evidence.

The acceptance quality gate is an actual deterministic 1280×720 Vulkan frame
rendered through MoltenVK. Two captures per variant must be byte-identical; the
all-pixel RGB relative RMSE against the full shader is `0.01982122` for fast10
and `0.06317374` for fast20, below the 6% and 12% limits. The frame hashes are:

```text
full   3933d429063facb2c4c76122b30aca4f160717fa4af7bf0bc79b07c54d4727c0
fast10 f4126511454fdb657a906deeec0bbce7cfc1fa6fc5362573e42b20c1a31f6583
fast20 a328d0f423cfb517e27c1b165894471717a3bffcf0c3becac8ba8b03f8332a88
```

`original-smoke/hw5-frame-metrics.json` binds those images to exact GLSL and
checked-in SPIR-V hashes. The 4,096-sample source-linked CPU model remains a
supplemental stage diagnostic, not the acceptance result: it consumes
pre-sampled irradiance, BRDF, and mip values independently of lookup
coordinates, so it cannot reproduce IBL coordinate/filter coupling. Its
analytic final-RGB values are `0.03928087 / 0.04281651`, and fast20's
normal/direct/linear-RGB breakdown is
`0.00708935 / 0.05662153 / 0.05291865`. Tests also reject a GLSL contract whose
declared behavior does not match its source. All three checked-in modules pass
`spirv-val`.

An earlier 2560×1440 MoltenVK scheduling smoke reported
`183.135 / 193.661 / 178.698` FPS for full/fast10/fast20 over four seconds.
That scene/display loop is not fragment-bound, the measurements predate the
final tangent-frame correction, and they do **not** establish a 10%/20%
frame-rate improvement. The verified result is a quality-bounded static
ALU/texture-cost reduction. Production performance must be re-profiled on the
target GPU with timestamp queries and a fragment-bound workload.

## Deterministic artifacts

`python -m games106.generate --output <empty-directory>` creates exactly
`hw0.png` through `hw5.png` and `metrics.json`. Two clean generations are
byte-identical, the fixed test rejects writing into a non-empty directory, and
the checked-in result tree digest is:

```text
2f7431593b907f99badf84c98cd7797c77b2fc8c2b2bb520eb510c9b8e0eab55
```

All six 384×240 images were visually inspected: triangle colors/coverage,
Buster hierarchy/material channels, all three VRS rates, QEM before/after
topology, RGBA8/ASTC comparison, and the three shader weighted costs are legible
and complete.

## GLSL and SPIR-V validation

The complete supported homework shader sweep is:

```text
compiled_and_validated=17 skipped_nv_vrs=1 failed=0
```

The one skipped shader declares `GL_NV_shading_rate_image`, matching the HW2
platform boundary. Modified HW1/HW5 GLSL was also compiled into the checked-in
SPIR-V consumed by the original binaries.

## Fresh MoltenVK build, captures, and validation

GLM 0.9.9.8 is vendored at commit
`bf71a834948186f4097caa076cd2663c69a10e1e` with its license and provenance;
the broken host-local MoltenVK symlink was removed. The framework captures the
presentable image before queue presentation with `vkCmdCopyImageToBuffer`, a
host-visible transfer buffer, and an explicit buffer memory barrier. A former
linear-image blit path crashed MoltenVK during teardown; a focused regression
forbids that path.

The reproducible macOS command is:

```text
bash assignments/games106/verify_macos.sh
```

It creates a fresh Ninja build, compiles HW0/HW1/HW4/HW5, recompiles and
byte-compares all 17 supported GLSL/SPIR-V pairs, runs every binary with Vulkan
validation, captures seven framebuffer cases twice, rejects any VUID, checks
byte determinism, and compares the PNG/metric evidence without updating it.
The final run completed with:

```text
HW5 captured RGB relative RMSE fast10=0.01982122 fast20=0.06317374
PASS games106 macOS: shaders=17 captures=7 validation=clean
```

HW0, both HW1 animation frames, HW4, and all three HW5 variants are non-empty,
visually meaningful 1280×720 images. There were no validation errors, crashes,
or asset-path fallbacks.

After the HW2 feedback remediation, a fresh AppleClang configuration also built
the preserved `homework2` target successfully:

```text
cmake --build /tmp/games106-hw2-feedback-build-2 \
  --target homework2 --parallel 6
[100%] Built target homework2
```

That is compile evidence only. The binary was not launched on MoltenVK because
the required NVIDIA extension is absent, and no runtime claim is attached to
this build.

## QEM original clean build, deterministic exports, and mesh audit

The former original lane exercised only row counts and used either an
attribute-free grid or a 0.999 ratio. A focused RED gate invoked the compiled
binary with an explicit output path and a 50% appearance-bearing fixture. The
old executable fell into the GUI, printed the libigl viewer usage, and timed out
without producing a file:

```text
GAMES106_QEM_BINARY=/tmp/games106-qem-build/GAMES106-HW5 \
  uv run --with pytest pytest \
  assignments/games106/tests/test_hw3_original_qem.py -q
FAILED ... compiled --headless export did not complete ... timed out after 30 seconds
```

`mesh-simplification/hw3/verify_original.sh` now performs the complete configure,
build, and focused test. The compiled C++ target exports deterministic indexed
OBJ data and reports a stable FNV-1a hash plus structural/attribute metrics.
The checked fixture has 128 triangles, real unit normals, bounded nonlinear
UVs, and a single disk boundary. Two runs per mode are byte-identical. The
focused gate independently parses the files and validates index bounds,
triangle uniqueness/area, manifold edge incidence, Euler characteristic,
boundary loops/extents, normals, UV bounds, target reduction, and cross-mode
geometry differences:

```text
GAMES106_QEM_BUILD_DIR=/tmp/games106-qem-acceptance-build \
  assignments/games106/mesh-simplification/hw3/verify_original.sh
.                                                                        [100%]
2 passed in 0.61s
```

Representative original-framework metrics at ratio 0.5 are:

```text
mode=position output_faces=64 vertices=40 boundary_loops=1 euler=1 mesh_hash=a1d233264f6ddef1
mode=normal   output_faces=64 vertices=41 boundary_loops=1 euler=1 mesh_hash=dbfb7a473fd031b5
mode=uv       output_faces=63 vertices=42 boundary_loops=1 euler=1 mesh_hash=4b8089191f298f4a
```

The three canonical triangle sets and all three byte hashes differ. Measured
directly from those C++ exports against the nearest source vertex, the
normal/UV RMS pairs are `0.111591 / 0.071636` (position),
`0.080255 / 0.057790` (normal), and `0.079845 / 0.050501` (UV). Thus the normal
mode reduces normal error by 28.1% relative to position-only, while the UV mode
reduces UV error by another 12.6% relative to normal mode. This comparison is
observable in original-lane output rather than inferred from the portable
Python implementation.

## Exact HW2 NVIDIA command

Run this on a Vulkan system whose selected NVIDIA device reports
`VK_NV_shading_rate_image`:

```text
cmake -S assignments/games106/vulkan -B build/games106-vulkan \
  -DCMAKE_BUILD_TYPE=Release
cmake --build build/games106-vulkan --target homework2 --parallel
VK_ICD_FILENAMES=/path/to/nvidia_icd.json \
  build/games106-vulkan/bin/homework2 --validation --benchmark \
  --benchwarmup 0 --benchruntime 5 \
  --benchfilename games106-hw2-nvidia.csv
```

Record `vulkaninfo` extension evidence, validation output, the CSV, and a
captured rate image before changing the original lane from
`external_platform_required`.

## Manifest updates

- HW0, HW1, HW3, HW4, and HW5: portable and original build/smoke lanes passed;
  state `original_verified`.
- HW2: portable lane passed; original lane and state
  `external_platform_required` with the exact NVIDIA command above.

`original_verified` for HW5 records successful original pipeline
creation/execution under validation; the non-fragment-bound MoltenVK numbers
above are explicitly not a 10%/20% performance claim.
