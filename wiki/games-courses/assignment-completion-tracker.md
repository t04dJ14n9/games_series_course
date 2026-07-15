# GAMES Assignment Completion Tracker

> Sources: GAMES course instructors, Unknown; local assignment manifest and verification reports, 2026-07-16
> Raw: [GAMES002](../../raw/games-courses/games002-official-course-materials.md); [GAMES101](../../raw/games-courses/games101-official-course-materials.md); [GAMES102](../../raw/games-courses/games102-official-course-materials.md); [GAMES103](../../raw/games-courses/games103-official-course-materials.md); [GAMES104](../../raw/games-courses/games104-official-course-materials.md); [GAMES105](../../raw/games-courses/games105-official-course-materials.md); [GAMES106](../../raw/games-courses/games106-official-course-materials.md); [GAMES201](../../raw/games-courses/games201-official-course-materials.md); [GAMES202](../../raw/games-courses/games202-official-course-materials.md); [GAMES301](../../raw/games-courses/games301-official-course-materials.md); [GAMES401](../../raw/games-courses/games401-official-course-materials.md)
> Updated: 2026-07-16

## Overview

This is the learner-facing control plane for the 58 public assignment artifacts in the [machine-readable manifest](../../assignments/manifest.json). As of 2026-07-16, every portable lane passes: 30 artifacts also pass their original framework, 27 have a verified portable implementation while an original runner is unavailable or externally gated, and GAMES106 HW2 explicitly requires NVIDIA Vulkan hardware. The checkboxes below are personal progress, not verification claims; change `- [ ]` to `- [x]` only after you can explain the invariant and reproduce the listed evidence.

The manifest also contains five `gated` notices for GAMES001, GAMES003, GAMES203, GAMES204, and GAMES302. Their public prompts are unavailable, so they are not invented and are not part of the 58-artifact total.

## How to Use the Tracker

1. Run commands from the repository root. Start with the course's portable command; it gives a deterministic semantic oracle on macOS.
2. Read the linked assignment README and identify inputs, state transition, invariants, and evidence before looking at implementation details.
3. Run the original lane when this machine supports it. `original_verified` means that lane has passed; `portable_verified` does not imply an original UI, dataset, or hardware run.
4. For an external gate, keep the learner box open until you attach evidence from the named platform. Do not reinterpret a CPU oracle as a DirectX, Unity, Vulkan-extension, or CUDA pass.
5. Record one backend translation: authority, tick/frame budget, lifecycle, cache or asset boundary, failure mode, and metric.

## Portable Command Catalog

The tables use these command labels so that a shared course suite is written once without hiding the actual command.

### P002

```sh
uv run --with pytest pytest assignments/games002/tests -q
```

### P101

```sh
uv run --with pytest pytest assignments/games101/tests -q
```

### P102

```sh
uv run --project assignments/games102 --with pytest \
  pytest assignments/games102/tests -q
```

### P103

```sh
PYTHONDONTWRITEBYTECODE=1 uv run --with pytest --with numpy \
  pytest assignments/games103/tests -q
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover \
  -s assignments/games103/UnityProject/Tools -p 'test_*.py' -v
```

### P104

```sh
uv run --with pytest --with numpy --with pillow \
  pytest assignments/games104/tests/test_games104.py -q
```

### P105

```sh
uv run --project assignments/games105 \
  pytest assignments/games105/tests -q
```

### P106

```sh
PYTHONDONTWRITEBYTECODE=1 uv run --python 3.12 \
  --with pytest --with numpy --with pillow \
  pytest -q assignments/games106/tests
```

### P201

```sh
uv run --with pytest --with numpy --with scipy --with pillow \
  pytest assignments/games201/tests/test_games201.py -q
```

### P202

```sh
PYTHONDONTWRITEBYTECODE=1 uv run --python 3.12 \
  --with pytest --with numpy --with pillow \
  pytest -q assignments/games202/tests
```

### P301

```sh
PYTHONDONTWRITEBYTECODE=1 uv run --with pytest --with numpy --with pillow \
  pytest assignments/games301/tests -q
```

### P401

```sh
PYTHONDONTWRITEBYTECODE=1 uv run --with pytest --with numpy --with pillow \
  pytest assignments/games401/tests/test_games401.py -q
```

## The 58 Public Artifacts

### GAMES002 — development-tool warm-up (4)

Manifest IDs: `games002-hw1`, `games002-hw2`, `games002-hw3`, `games002-hw4`.

| Learner | Artifact | Evidence state | Portable | Original command or boundary |
|---|---|---|---|---|
| - [ ] | [HW1 — file automation](../../assignments/games002/hw1-file-automation/README.md) | `original_verified` | [P002](#p002) | `bash assignments/games002/hw1-file-automation/run.sh`; macOS verified |
| - [ ] | [HW2 — build and sorting benchmark](../../assignments/games002/hw2-build-and-benchmark/README.md) | `original_verified` | [P002](#p002) | [CMake/CTest procedure](../../assignments/games002/hw2-build-and-benchmark/README.md); macOS verified |
| - [ ] | [HW3 — mesh simplification](../../assignments/games002/hw3-mesh-simplification/README.md) | `original_verified` | [P002](#p002) | `python3 assignments/games002/hw3-mesh-simplification/simplify.py --verify`; macOS verified |
| - [ ] | [HW4 — physics animation and report](../../assignments/games002/hw4-physics-animation-report/README.md) | `portable_verified` | [P002](#p002) | `paraview --data="$PWD/assignments/games002/hw4-physics-animation-report/results/sequence.pvd"`; ParaView not installed |

### GAMES101 — graphics foundations (10)

Manifest IDs: `games101-hw0`, `games101-hw1`, `games101-hw2`, `games101-hw3`, `games101-hw4`, `games101-hw5`, `games101-hw6`, `games101-hw7`, `games101-hw8`, `games101-final`.

| Learner | Artifact | Evidence state | Portable | Original command or boundary |
|---|---|---|---|---|
| - [ ] | [HW0 — transformation warm-up](../../assignments/games101/hw0/README.md) | `original_verified` | [P101](#p101) | [native CMake/CTest gate](../../assignments/games101/hw0/README.md); macOS verified |
| - [ ] | [HW1 — model and projection matrices](../../assignments/games101/hw1/README.md) | `original_verified` | [P101](#p101) | [native rasterizer gate](../../assignments/games101/hw1/README.md); AppleClang/OpenCV verified |
| - [ ] | [HW2 — rasterization and z-buffer](../../assignments/games101/hw2/README.md) | `original_verified` | [P101](#p101) | [native rasterizer gate](../../assignments/games101/hw2/README.md); AppleClang/OpenCV verified |
| - [ ] | [HW3 — shader pipeline](../../assignments/games101/hw3/README.md) | `original_verified` | [P101](#p101) | [native shader-lab gate](../../assignments/games101/hw3/README.md); AppleClang/OpenCV verified |
| - [ ] | [HW4 — Bézier curve](../../assignments/games101/hw4/README.md) | `original_verified` | [P101](#p101) | [native headless renderer](../../assignments/games101/hw4/README.md); macOS verified |
| - [ ] | [HW5 — ray casting and intersections](../../assignments/games101/hw5/README.md) | `original_verified` | [P101](#p101) | [native ray-casting gate](../../assignments/games101/hw5/README.md); macOS verified |
| - [ ] | [HW6 — BVH acceleration](../../assignments/games101/hw6/README.md) | `original_verified` | [P101](#p101) | [native BVH render](../../assignments/games101/hw6/README.md); macOS verified |
| - [ ] | [HW7 — path tracing](../../assignments/games101/hw7/README.md) | `original_verified` | [P101](#p101) | [seeded Cornell-box render](../../assignments/games101/hw7/README.md); macOS verified |
| - [ ] | [HW8 — mass-spring rope](../../assignments/games101/hw8/README.md) | `original_verified` | [P101](#p101) | [native smoke and screenshot](../../assignments/games101/hw8/README.md); macOS verified |
| - [ ] | [Final — authoritative server-state visualizer](../../assignments/games101/final-authoritative-dedicated-server-visualizer/README.md) | `original_verified` | [P101](#p101) | [native probe](../../assignments/games101/final-authoritative-dedicated-server-visualizer/README.md); macOS verified |

### GAMES102 — geometry modeling and processing (10)

Manifest IDs: `games102-hw1`, `games102-hw2`, `games102-hw3`, `games102-hw4`, `games102-hw5`, `games102-hw6`, `games102-hw7`, `games102-hw8`, `games102-hw9`, `games102-hw10`.

| Learner | Artifact | Evidence state | Portable | Original command or boundary |
|---|---|---|---|---|
| - [ ] | [HW1 — data fitting](../../assignments/games102/hw1/README.md) | `portable_verified` | [P102](#p102) | Official Utopia runner requires Windows/DirectX 12 |
| - [ ] | [HW2 — RBF fitting](../../assignments/games102/hw2/README.md) | `portable_verified` | [P102](#p102) | Prompt permits Python; no recovered official Utopia target |
| - [ ] | [HW3 — parametric curve](../../assignments/games102/hw3/README.md) | `portable_verified` | [P102](#p102) | Official Utopia runner requires Windows/DirectX 12 |
| - [ ] | [HW4 — cubic spline editor](../../assignments/games102/hw4/README.md) | `portable_verified` | [P102](#p102) | Official Utopia runner requires Windows/DirectX 12 |
| - [ ] | [HW5 — subdivision curves](../../assignments/games102/hw5/README.md) | `portable_verified` | [P102](#p102) | Official Utopia runner requires Windows/DirectX 12 |
| - [ ] | [HW6 — local minimal surface](../../assignments/games102/hw6/README.md) | `portable_verified` | [P102](#p102) | Official Utopia runner requires Windows/DirectX 12 |
| - [ ] | [HW7 — global minimal surface and parameterization](../../assignments/games102/hw7/README.md) | `portable_verified` | [P102](#p102) | Official Utopia runner requires Windows/DirectX 12 |
| - [ ] | [HW8 — Lloyd CVT](../../assignments/games102/hw8/README.md) | `portable_verified` | [P102](#p102) | Algorithm prompt only; no recovered official Utopia target |
| - [ ] | [HW9 — QEM simplification](../../assignments/games102/hw9/README.md) | `portable_verified` | [P102](#p102) | Algorithm prompt only; no recovered official Utopia target |
| - [ ] | [HW10 — surface reconstruction](../../assignments/games102/hw10/README.md) | `portable_verified` | [P102](#p102) | Algorithm prompt only; no recovered official Utopia target |

### GAMES103 — physics-based animation (4)

Manifest IDs: `games103-hw1`, `games103-hw2`, `games103-hw3`, `games103-hw4`.

| Learner | Artifact | Evidence state | Portable | Original command or boundary |
|---|---|---|---|---|
| - [ ] | [HW1 — Angry Bunny rigid body](../../assignments/games103/UnityProject/Assets/GAMES103/HW1) | `portable_verified` | [P103](#p103) | [Unity batch command](../../assignments/games103/README.md); exact 2022.3.74f1 ARM64 editor unavailable |
| - [ ] | [HW2 — cloth simulation](../../assignments/games103/UnityProject/Assets/GAMES103/HW2) | `portable_verified` | [P103](#p103) | [Unity batch command](../../assignments/games103/README.md); exact editor unavailable |
| - [ ] | [HW3 — Bouncy House FEM](../../assignments/games103/UnityProject/Assets/GAMES103/HW3) | `portable_verified` | [P103](#p103) | [Unity batch command](../../assignments/games103/README.md); exact editor unavailable |
| - [ ] | [HW4 — pool ripples](../../assignments/games103/UnityProject/Assets/GAMES103/HW4) | `portable_verified` | [P103](#p103) | [Unity batch command](../../assignments/games103/README.md); exact editor unavailable |

### GAMES104 — modern game-engine exercises (4)

Manifest IDs: `games104-pa01`, `games104-pa02`, `games104-pa03`, `games104-pa04`.

| Learner | Artifact | Evidence state | Portable | Original command or boundary |
|---|---|---|---|---|
| - [ ] | [PA01 — build and run Pilot Engine](../../assignments/games104/piccolo/pa01/README.md) | `portable_verified` | [P104](#p104) | Legacy original requires x86_64 macOS/Xcode 12.3-era toolchain and a no-space checkout |
| - [ ] | [PA02 — rendering](../../assignments/games104/piccolo/pa02/README.md) | `portable_verified` | [P104](#p104) | Same x86_64 legacy gate; arm64/Xcode 26.6 cannot compile generated reflection metadata |
| - [ ] | [PA03 — animation and physics](../../assignments/games104/piccolo/pa03/README.md) | `portable_verified` | [P104](#p104) | Same x86_64 legacy gate |
| - [ ] | [PA04 — tool chains](../../assignments/games104/piccolo/pa04/README.md) | `portable_verified` | [P104](#p104) | Same x86_64 legacy gate |

### GAMES105 — character animation (4)

Manifest IDs: `games105-lab1`, `games105-lab2`, `games105-labs`, `games105-lab3`.

| Learner | Artifact | Evidence state | Portable | Original command or boundary |
|---|---|---|---|---|
| - [ ] | [Lab 1 — forward and inverse kinematics](../../assignments/games105/lab1/README.md) | `original_verified` | [P105](#p105) | [Panda3D smoke](../../assignments/games105/README.md); Apple arm64 offscreen and bounded onscreen verified |
| - [ ] | [Lab 2 — motion processing](../../assignments/games105/lab2/README.md) | `original_verified` | [P105](#p105) | [Panda3D smoke](../../assignments/games105/README.md); Apple arm64 verified |
| - [ ] | [Labs — linear blend skinning](../../assignments/games105/labs/README.md) | `original_verified` | [P105](#p105) | [Panda3D smoke](../../assignments/games105/README.md); large `test.bam` must be reacquired for a fresh checkout |
| - [ ] | [Lab 3 — physics-based character control](../../assignments/games105/lab3/README.md) | `original_verified` | [P105](#p105) | [600-frame/19,200-substep smoke](../../assignments/games105/README.md); Apple arm64 verified |

### GAMES106 — modern graphics pipeline (6)

Manifest IDs: `games106-hw0`, `games106-hw1`, `games106-hw2`, `games106-hw3`, `games106-hw4`, `games106-hw5`.

| Learner | Artifact | Evidence state | Portable | Original command or boundary |
|---|---|---|---|---|
| - [ ] | [HW0 — Vulkan triangle](../../assignments/games106/vulkan/homework/homework0) | `original_verified` | [P106](#p106) | `bash assignments/games106/verify_macos.sh`; Vulkan through MoltenVK/Metal verified |
| - [ ] | [HW1 — GLTF animation and PBR](../../assignments/games106/vulkan/hw1/README.md) | `original_verified` | [P106](#p106) | Shared `verify_macos.sh`; two animation times and validation-clean captures |
| - [ ] | [HW2 — variable-rate shading](../../assignments/games106/vulkan/hw2/README.md) | `external_platform_required` | [P106](#p106) | NVIDIA Vulkan with `VK_NV_shading_rate_image`; MoltenVK cannot supply this extension |
| - [ ] | [HW3 — attribute-aware QEM](../../assignments/games106/mesh-simplification/hw3/README.md) | `original_verified` | [P106](#p106) | `bash assignments/games106/mesh-simplification/hw3/verify_original.sh`; macOS verified |
| - [ ] | [HW4 — runtime texture compression](../../assignments/games106/vulkan/hw4/README.md) | `original_verified` | [P106](#p106) | Shared `verify_macos.sh`; ASTC KTX/MoltenVK capture verified |
| - [ ] | [HW5 — shader simplification](../../assignments/games106/vulkan/hw5/README.md) | `original_verified` | [P106](#p106) | Shared `verify_macos.sh`; variants execute on MoltenVK, but NVIDIA timing remains a separate performance claim |

### GAMES201 — advanced physics engines (4)

Manifest IDs: `games201-hw0`, `games201-hw1`, `games201-topopt`, `games201-final`.

| Learner | Artifact | Evidence state | Portable | Original command or boundary |
|---|---|---|---|---|
| - [ ] | [HW0 — Taichi warm-up](../../assignments/games201/hw0-taichi/README.md) | `original_verified` | [P201](#p201) | [Taichi headless command](../../assignments/games201/hw0-taichi/README.md); Metal selected on Apple M3 Pro |
| - [ ] | [HW1 — implicit integrator](../../assignments/games201/hw1-implicit-integrator/README.md) | `portable_verified` | [P201](#p201) | Prompt allows any implementation; no separate official runner/scaffold |
| - [ ] | [Topology optimization](../../assignments/games201/topopt/README.md) | `original_verified` | [P201](#p201) | `bash assignments/games201/topopt/verify_original.sh`; x86_64 build runs through Rosetta |
| - [ ] | [Final — deterministic MLS-MPM engine](../../assignments/games201/final-physics-engine/README.md) | `original_verified` | [P201](#p201) | [Taichi headless command](../../assignments/games201/final-physics-engine/README.md); Metal selected on Apple M3 Pro |

### GAMES202 — high-quality real-time rendering (6)

Manifest IDs: `games202-hw0`, `games202-hw1`, `games202-hw2`, `games202-hw3`, `games202-hw4`, `games202-hw5`.

| Learner | Artifact | Evidence state | Portable | Original command or boundary |
|---|---|---|---|---|
| - [ ] | [HW0 — Blinn–Phong shading](../../assignments/games202/hw0/README.md) | `original_verified` | [P202](#p202) | `bash assignments/games202/verify_browser_evidence.sh hw0`; WebGL via Metal verified |
| - [ ] | [HW1 — shadow mapping, PCF, and PCSS](../../assignments/games202/hw1/README.md) | `original_verified` | [P202](#p202) | `bash assignments/games202/verify_browser_evidence.sh hw1`; WebGL via Metal verified |
| - [ ] | [HW2 — precomputed radiance transfer](../../assignments/games202/hw2/README.md) | `original_verified` | [P202](#p202) | `bash assignments/games202/hw2/verify_original.sh`; native Nori plus viewer evidence verified |
| - [ ] | [HW3 — screen-space ray-traced GI](../../assignments/games202/hw3/README.md) | `original_verified` | [P202](#p202) | `bash assignments/games202/verify_browser_evidence.sh hw3`; WebGL via Metal verified |
| - [ ] | [HW4 — Kulla–Conty compensation](../../assignments/games202/hw4/README.md) | `original_verified` | [P202](#p202) | `bash assignments/games202/hw4/verify_original.sh`; native LUT tools plus WebGL verified |
| - [ ] | [HW5 — real-time denoising](../../assignments/games202/hw5/README.md) | `portable_verified` | [P202](#p202) plus [native CTest](../../assignments/games202/hw5/denoiser/README.md) | C++ algorithm/CTest pass; official EXR and matrix sequence is password-gated and absent |

### GAMES301 — surface parameterization (4)

Manifest IDs: `games301-hw1`, `games301-hw2`, `games301-hw3`, `games301-hw4`.

| Learner | Artifact | Evidence state | Portable | Original command or boundary |
|---|---|---|---|---|
| - [ ] | [HW1 — Tutte and Floater](../../assignments/games301/hw1/README.md) | `portable_verified` | [P301](#p301) | Recovered Qt/OpenGL viewer requires Qt 5; dependency install did not complete on this Mac |
| - [ ] | [HW2 — symmetric Dirichlet](../../assignments/games301/hw2/README.md) | `portable_verified` | [P301](#p301) | Same Qt 5 viewer gate; narrow AppleClang formula smoke is not the original UI |
| - [ ] | [HW3 — free-boundary parameterization](../../assignments/games301/hw3/README.md) | `portable_verified` | [P301](#p301) | Same Qt 5 viewer gate |
| - [ ] | [HW4 — Boundary First Flattening](../../assignments/games301/hw4/README.md) | `portable_verified` | [P301](#p301) | Same Qt 5 viewer gate |

### GAMES401 — PeriDyno/CUDA physics (2)

Manifest IDs: `games401-hw1`, `games401-final`.

| Learner | Artifact | Evidence state | Portable | Original command or boundary |
|---|---|---|---|---|
| - [ ] | [HW1 — CUDA duplicate removal](../../assignments/games401/homework1/README.md) | `portable_verified` | [P401](#p401) | `bash assignments/games401/verify_nvidia.sh` on NVIDIA Linux/Windows; Apple Silicon has no CUDA runtime |
| - [ ] | [Final — PeriDyno simulation](../../assignments/games401/final-simulation/README.md) | `portable_verified` | [P401](#p401) | Same pinned NVIDIA/CUDA verifier; external evidence required |

## Completion Snapshot

When you finish a course, add a short note beside this table rather than changing its verification state:

| Scope | Public artifacts | Portable pass | Original pass | External/not-run original lane |
|---|---:|---:|---:|---:|
| All courses | 58 | 58 | 30 | 28 |

The final column is 13 explicit external-platform requirements plus 15 truthful `not_run` lanes. One of the 13—GAMES106 HW2—is also the only artifact whose overall state is `external_platform_required`; the others retain portable verification.

## See Also

- [GAMES101–102 Assignment Workbook](games101-102-assignment-workbook.md)
- [Engine, Animation, and Graphics-Pipeline Assignment Workbook](engine-animation-pipeline-assignment-workbook.md)
- [Advanced Simulation and Rendering Assignment Workbook](advanced-simulation-rendering-assignment-workbook.md)
- [Backend to Game-Backend Learning Path](backend-to-game-engine-learning-path.md)
- [GAMES Course Catalog](games-course-catalog.md)
