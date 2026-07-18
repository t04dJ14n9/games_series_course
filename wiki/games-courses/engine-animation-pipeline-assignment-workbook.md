# Engine, Animation, and Graphics-Pipeline Assignment Workbook

> Sources: GAMES103, GAMES104, GAMES105, and GAMES106 instructors, Unknown; local assignment verification reports, 2026-07-16
> Raw: [GAMES103](../../raw/games-courses/games103-official-course-materials.md); [GAMES104](../../raw/games-courses/games104-official-course-materials.md); [GAMES105](../../raw/games-courses/games105-official-course-materials.md); [GAMES106](../../raw/games-courses/games106-official-course-materials.md)
> Updated: 2026-07-16

## Overview

This workbook is the architectural center of the course archive for a backend engineer. GAMES104 names engine subsystems and lifecycles; GAMES103 makes authoritative simulation concrete; GAMES105 shows how character state becomes motion and control; GAMES106 exposes the GPU pipeline that consumes replicated or predicted presentation state. Study them together so “game backend” does not collapse into ordinary services with a game-themed API.

The graphics policy is deliberate: learn Vulkan concepts and keep Vulkan/GLSL/SPIR-V as the source implementation, execute supported paths locally through MoltenVK-to-Metal, and reserve native NVIDIA Vulkan for the extension or performance claims that actually require it.

## Prerequisites

- Complete GAMES101 HW0–HW2 and HW8, or be able to explain transforms, rasterization, fixed-step integration, and interpolation.
- Read GAMES104 lectures 1–3 and 18–20 in the [GAMES104 study guide](games104-game-engine-study-guide.md).
- Know basic C++, Python, C#, CMake, and test-driven debugging. You do not need prior Unity or Vulkan production experience.
- Keep the [assignment tracker](assignment-completion-tracker.md) open; it separates semantic evidence from original-framework evidence.

## Recommended Order

| Stage | Artifacts | Question to answer |
|---|---|---|
| 1. Engine shell | GAMES104 PA01, then PA04 | Who owns objects, metadata, tools, serialization, and startup/teardown? |
| 2. Authoritative physics | GAMES103 HW1–HW4 | What state advances on a fixed tick, and which invariants detect divergence? |
| 3. Character state | GAMES105 Lab 1, Lab 2, Labs, Lab 3 | Which motion is authored, derived, controlled, predicted, or simulated? |
| 4. Presentation pipeline | GAMES104 PA02–PA03, then GAMES106 HW0–HW5 | How does authoritative state become GPU resources and pixels under a frame budget? |
| 5. Integration review | Revisit PA03 and GAMES106 HW1/HW5 | Where are the server/client ownership and performance boundaries? |

## Run the Baseline Gates

```sh
PYTHONDONTWRITEBYTECODE=1 uv run --with pytest --with numpy \
  pytest assignments/games103/tests -q
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover \
  -s assignments/games103/UnityProject/Tools -p 'test_*.py' -v

uv run --with pytest --with numpy --with pillow \
  pytest assignments/games104/tests/test_games104.py -q

uv run --project assignments/games105 \
  pytest assignments/games105/tests -q

PYTHONDONTWRITEBYTECODE=1 uv run --python 3.12 \
  --with pytest --with numpy --with pillow \
  pytest -q assignments/games106/tests
```

These suites are deterministic oracles and source-integration checks. They do not silently promote an unavailable Unity editor, legacy x86_64 engine build, NVIDIA Vulkan extension, or CUDA-like performance claim into a local original pass.

## Assignment Lab Map

### GAMES104 — engine architecture and toolchain

| Artifact | Runnable exercise | Why it matters server-side | Acceptance evidence |
|---|---|---|---|
| [PA01 — build/run Pilot](../../assignments/games104/piccolo/pa01/README.md) | Trace engine start, world loading, object creation/deletion, save, and reload in the portable model | Dedicated servers are lifecycle-managed worlds, not request handlers | Portable lifecycle and serialization tests pass; legacy editor build remains external |
| [PA04 — tool chains](../../assignments/games104/piccolo/pa04/README.md) | Change reflected jump-speed data, serialize, reload, and identify version boundaries | Live services depend on data authored by tools they do not execute | Reflection/schema round-trip tests pass; original x86_64 editor is externally gated |
| [PA02 — rendering](../../assignments/games104/piccolo/pa02/README.md) | Apply a color-grading transform and trace resource ownership | Server choices influence what state and LOD a client must render | Image-oracle tests pass; original Pilot renderer requires legacy host/toolchain |
| [PA03 — animation/physics](../../assignments/games104/piccolo/pa03/README.md) | Trace idle/walk/run/jump blending and collision sliding as state transitions | Gameplay authority, animation intent, and rendered pose are different layers | Blend/collision oracles pass; original editor runtime remains external |

### GAMES103 — authoritative physics

| Artifact | Runnable exercise | Why it matters server-side | Acceptance evidence |
|---|---|---|---|
| [HW1 — rigid bunny](../../assignments/games103/README.md#hw1--rigid-body-and-shape-matching) | Launch/contact/reset the body; compare impulse and shape-matching formulations | Server collision authority depends on frames, inertia, and stable contact rules | Quaternion, inertia, impulse, rigid-invariance, and source-wiring tests pass |
| [HW2 — cloth](../../assignments/games103/README.md#hw2--pbd-and-implicit-cloth) | Compare PBD and implicit cloth with fixed pins and sphere contact | Most cloth is cosmetic, but the exercise teaches fixed state, constraints, and separation from rendering | Pin, equal/opposite gradient, finite-difference, and collision tests pass |
| [HW3 — tetrahedral FEM](../../assignments/games103/README.md#hw3--tetrahedral-stvk-fem) | Apply the impulse and inspect energy under rest, rotation, and deformation | Destructible/gameplay geometry may require authoritative aggregate state even when visual deformation is client-side | Rest/rotation energy and force-derivative invariants pass |
| [HW4 — shallow waves](../../assignments/games103/README.md#hw4--shallow-waves-and-block-coupling) | Add a zero-volume ripple, move obstacles, and measure the pressure residual | Environmental simulation demands explicit conservation, convergence, and authority scope | Constant-field, volume, mask, residual, and deterministic-output tests pass |

### GAMES105 — character animation and control

| Artifact | Runnable exercise | Why it matters server-side | Acceptance evidence |
|---|---|---|---|
| [Lab 1 — FK/IK](../../assignments/games105/lab1/README.md) | Solve a reachable and unreachable target; inspect local/global rotations | A server often validates targets and motion intent rather than every rendered joint | Kinematic/quaternion tests and Panda3D smoke pass on Apple arm64 |
| [Lab 2 — motion processing](../../assignments/games105/lab2/README.md) | Align root trajectory and switch motion states under a controller | Locomotion state, root motion, prediction, and correction must share a contract | Trajectory/controller metrics and bounded viewer captures pass |
| [Labs — linear blend skinning](../../assignments/games105/labs/README.md) | Skin the supplied model and distinguish rest-joint from current-joint transforms | Skinning is presentation; replicate compact pose/intent rather than vertices | 16,340 finite vertices and original-viewer evidence pass when the large asset is present |
| [Lab 3 — physics control](../../assignments/games105/lab3/README.md) | Run 600 frames and inspect height, displacement, and tilt thresholds | Controller stability needs machine-checkable SLOs, not a “looks upright” judgment | 19,200 ODE substeps stay within enforced standing thresholds |

### GAMES106 — Vulkan pipeline and optimization

| Artifact | Runnable exercise | Why it matters server-side | Acceptance evidence |
|---|---|---|---|
| [HW0 — Vulkan triangle](../../assignments/games106/vulkan/hw0/README.md) | Build, submit, synchronize, and capture one validation-clean frame | Explicit APIs make resource lifecycle and dependency edges visible | GLSL/SPIR-V validation, clean build, two deterministic MoltenVK captures |
| [HW1 — GLTF animation/PBR](../../assignments/games106/vulkan/hw1/README.md) | Trace asset load, node animation, material, descriptor, and frame data | Network state eventually joins an asset/version/material pipeline on the client | Distinct animation times, PBR/TBN checks, and validation-clean captures pass |
| [HW2 — variable-rate shading](../../assignments/games106/vulkan/hw2/README.md) | Run the content/motion policy oracle locally; execute extension path on NVIDIA Vulkan | Relevancy and visual importance are joint server/client budget decisions | Portable feedback/hysteresis tests pass; original `VK_NV_shading_rate_image` run is external |
| [HW3 — attribute-aware QEM](../../assignments/games106/mesh-simplification/hw3/README.md) | Simplify an appearance-bearing mesh in position/normal/UV modes | LOD saves bandwidth and GPU cost but must preserve gameplay-visible boundaries | Clean C++ verifier checks determinism, area, topology, boundary, normals, UVs, and mode differences |
| [HW4 — texture compression](../../assignments/games106/vulkan/hw4/README.md) | Load/capture the ASTC cubemap and compare quality/size metrics | Asset delivery and memory budgets are backend/platform contracts too | Actual KTX mips/faces and MoltenVK framebuffer evidence pass |
| [HW5 — shader simplification](../../assignments/games106/vulkan/hw5/README.md) | Compare baseline/10%/20% variants using shader cost and image-quality metrics | Optimization claims need a scoped workload, quality bound, and hardware identity | Three variants execute and differ; SPIR-V cost/quality evidence passes; NVIDIA timing is not inferred |

## Original-Framework Exercises

Run only the lanes your host supports:

```sh
# GAMES105: genuine official framework, bounded offscreen window
uv run --project assignments/games105 python \
  assignments/games105/tools/run_original_smokes.py \
  --lab lab3 --window offscreen --frames 600 \
  --output-dir /tmp/games105-original-smoke

# GAMES106: clean Vulkan build, shader checks, and deterministic captures on macOS
bash assignments/games106/verify_macos.sh
```

For GAMES103, the exact Unity editor command is documented in its [project README](../../assignments/games103/README.md#original-unity-runtime). For GAMES104, follow each PA README only on the named x86_64/Xcode-era host. For GAMES106 HW2, use the NVIDIA command in the [assignment tracker](assignment-completion-tracker.md#games106--modern-graphics-pipeline-6) and retain the device/driver/extension report with the capture.

## Acceptance Protocol

Complete an artifact only when your note answers all six questions:

1. **Ownership:** Which subsystem owns authoritative, derived, and presentation state?
2. **Timing:** Does it run on a fixed tick, each frame, on demand, or as an offline job?
3. **Lifecycle:** What creates, invalidates, reloads, and destroys the state?
4. **Determinism:** Which seeds, inputs, platform versions, and tolerances make it replayable?
5. **Evidence:** Which invariant, test, metric, and original capture support the claim?
6. **Failure:** What happens on missed budget, version skew, lost asset, bad frame, reconnect, or rollback?

Do not accept a screenshot without validation output or an invariant. Do not accept a unit test as proof that an unavailable original framework ran.

## macOS, NVIDIA, Windows, and Data Boundary

- **Unity:** GAMES103 portable physics and imported-source checks pass on macOS. Unity 2022.3.74f1 ARM64 is unavailable from the configured distribution, so scene compilation/runtime remains `not_run`.
- **Pilot/Piccolo:** GAMES104's legacy generated reflection metadata requires an x86_64 macOS/Xcode 12.3-era environment and a path without spaces. Portable behavior tests pass on this Apple Silicon host; the original editor does not.
- **Character framework:** GAMES105 Panda3D/ODE lanes run on Apple arm64. Linear blend skinning additionally needs the upstream 155 MB `test.bam`, which must be reacquired rather than committed to a normal Git repository.
- **Vulkan:** HW0, HW1, HW4, and HW5 run through MoltenVK to Metal with validation and captures. This preserves Vulkan concepts and source while acknowledging the translation layer.
- **NVIDIA Vulkan:** HW2 depends on `VK_NV_shading_rate_image`; its original lane must run on compatible NVIDIA Vulkan hardware. MoltenVK tests cannot satisfy that extension gate.
- **Performance:** A shader's static cost and quality metrics are portable evidence. A “10%/20% faster” wall-clock claim belongs to the exact GPU, driver, resolution, scene, and bottleneck used to measure it.

## Reflection Questions

1. Which GAMES103 state would you replicate, predict, interpolate, or keep cosmetic for a multiplayer game, and why?
2. Where should root motion be authoritative: input intent, animation trajectory, collision capsule, or rendered skeleton?
3. Map Pilot's world/object/component lifecycle to Unreal's process, game instance, world, actor, component, and subsystem lifecycles.
4. What client rendering cost should influence server relevancy or update frequency without allowing clients to control authority?
5. How would you detect and debug a one-frame resource-lifetime bug versus a one-tick simulation divergence?
6. What additional evidence is required before promoting an Apple/MoltenVK result to a native NVIDIA Vulkan performance claim?

## See Also

- [GAMES Assignment Completion Tracker](assignment-completion-tracker.md)
- [GAMES104 Game-Engine Study Guide](games104-game-engine-study-guide.md)
- [Simulation and Animation Track](simulation-and-animation-track.md)
- [Toolchain and Rendering-Pipeline Track](toolchain-and-rendering-pipeline-track.md)
- [Backend to Game-Backend Learning Path](backend-to-game-engine-learning-path.md)
- [Advanced Simulation and Rendering Assignment Workbook](advanced-simulation-rendering-assignment-workbook.md)
