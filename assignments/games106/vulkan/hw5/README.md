# HW5 — PBR shader simplification

## Algorithm

The full shader is the quality reference. `fast10` algebraically cancels two
Schlick-GGX divisions, expands both fifth powers exactly as multiplies, and
removes a redundant manual cubemap blend. `fast20` also uses fourth-power
Fresnel, a cheaper tone map, asset-normalized tangents without redundant
per-fragment normalization, and a square-root approximation to the usual 2.2
gamma transfer paired with a denominator-2 Reinhard curve calibrated against
the reference output transfer. Runtime UI can switch among three independently
compiled pipelines.

## Run

Compile each fragment variant with `glslangValidator -V -Os`, optimize it with
`spirv-opt -O`, and inspect it with `spirv-dis`. Build `homework5`, then choose
Full, Fast 10%, or Fast 20% in the overlay. The macOS smoke runs through MoltenVK.

## Verification

The acceptance gate uses actual pixels from deterministic 1280×720 Vulkan
frames rendered through MoltenVK. Each variant is captured twice, the two runs
must be byte-identical, and the all-pixel RGB relative RMSE against the full
shader is 0.01982122 for `fast10` and 0.06317374 for `fast20`, below the 6% and
12% limits. `original-smoke/hw5-frame-metrics.json` binds those measurements to
the captured PNG hashes plus the exact GLSL and checked-in SPIR-V hashes.

A fixed 4,096-sample source-linked analytic model is retained as supplemental
stage diagnostics. It evaluates tangent-space normals, direct lighting,
GGX/visibility/Fresnel, pre-sampled BRDF/irradiance/prefiltered values, AO,
exposure, tone mapping, and gamma. Its 0.03928087/0.04281651 final-RGB values
are not the acceptance result: because texture samples are supplied
independently of lookup coordinates, it cannot reproduce IBL
coordinate/filter coupling. The stage breakdown in `results/metrics.json`
helps localize equation changes; fast20's analytic normal and linear-RGB errors
are 0.00708935 and 0.05291865.

Static costs are derived from the three actual optimized SPIR-V modules, not
authored constants. The model counts scalar arithmetic as 1 unit per lane,
division as 8, texture requests as 24, `Sqrt` as 8 per lane, and `Pow` as 12 per
lane. It expands `Normalize(n)` to `3n+7`, dot products to `2n-1`, and similarly
documents cross/reflect/mix/matrix costs in `shader_simplification.py`.

The measured weighted costs are `868 / 781 / 687` for full/fast10/fast20: a
10.023041% and 20.852535% reduction. Evidence records each GLSL SHA-256,
optimized-SPIR-V SHA-256, raw opcode counts, and category breakdown. All shaders
are SPIR-V validated and the original pipelines are created under Vulkan
validation. These exact totals were produced with glslang 16.4.0 and
SPIRV-Tools 2026.2; rerun the evidence after a compiler-toolchain upgrade.

An earlier 2560×1440 MoltenVK scheduling smoke, before the final tangent-frame
correction, measured
`183.135 / 193.661 / 178.698` FPS for full/fast10/fast20 over four seconds.
Fast10 was 5.75% faster and fast20 was 2.42% slower in this run. The smoke is
not fragment-bound, so it does not establish a 10%/20% frame-rate improvement
and no such claim is made; the values are retained only as a warning against
using whole-frame FPS to judge this shader change.

## Limitations

The optimized-SPIR-V model is a reproducible static proxy, not a universal frame
time guarantee. Actual speedup depends on GPU occupancy, texture latency,
compiler scheduling, scene overdraw, and whether the frame is fragment-bound.
The supplemental analytic model mirrors checked shader equations, but its
pre-sampled texture inputs do not model coordinate/filter coupling, derivative
precision, implementation-specific filtering, or Metal compiler scheduling.
The captured-frame quality gate covers the concrete MoltenVK scene; profile a
fragment-bound workload with timestamp queries and capture images on every
target GPU before making a production frame-rate claim.
