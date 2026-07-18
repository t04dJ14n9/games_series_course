# GAMES101–102 Assignment Workbook

> Sources: GAMES002, GAMES101, and GAMES102 instructors, Unknown; local assignment verification reports, 2026-07-16
> Raw: [GAMES002](../../raw/games-courses/games002-official-course-materials.md); [GAMES101](../../raw/games-courses/games101-official-course-materials.md); [GAMES102](../../raw/games-courses/games102-official-course-materials.md)
> Updated: 2026-07-16

## Overview

This workbook turns the tooling, graphics, and geometry foundations into a sequence a traditional backend developer can consume. The goal is not merely to render pictures: it is to learn coordinate contracts, deterministic numerical state, spatial indexes, approximation budgets, and offline-to-runtime data pipelines. GAMES002 is the toolchain warm-up; GAMES101 supplies the real-time vocabulary; GAMES102 shows how assets and spatial data are produced and simplified before a server or client consumes them.

Use the [58-artifact tracker](assignment-completion-tracker.md) for exact verification states and commands. Use this page to decide what to learn from each run.

## Prerequisites

- Comfortable reading Python and C++; no prior graphics API experience is required.
- Linear algebra at the level of vectors, matrices, dot/cross products, and solving a small linear system.
- `uv`, CMake, Ninja, AppleClang, and OpenCV for the native GAMES101 lane. The portable suites bootstrap their Python packages.
- A willingness to treat every image as evidence only after a numerical invariant or deterministic command also passes.

If transforms are rusty, read the transform and rasterization portions of the [GAMES101 Foundations Study Guide](games101-foundations-study-guide.md) before HW1–HW3.

## Recommended Order

| Sprint | Artifacts | Learning objective | Exit evidence |
|---|---|---|---|
| 0. Reproducible tools | GAMES002 HW1–HW4 | Build, benchmark, transform, and inspect data reproducibly | Portable suite plus HW1–HW3 original gates |
| 1. Spaces and samples | GAMES101 HW0–HW4 | Move from world state to screen samples without mixing coordinate systems | Native images plus matrix/raster invariants |
| 2. Queries and stochastic work | GAMES101 HW5–HW7 | Build acceleration structures and make random work replayable | BVH equivalence and seeded render hashes |
| 3. Real-time state | GAMES101 HW8 and final | Step authoritative state and project it for observation | Fixed-step rope evidence and server-state probe |
| 4. Asset/geometry pipeline | GAMES102 HW1–HW10 | Fit, parameterize, optimize, simplify, and reconstruct geometry | Deterministic metrics and result artifacts |

## Run the Baseline Gates

```sh
uv run --with pytest pytest assignments/games002/tests -q
uv run --with pytest pytest assignments/games101/tests -q
uv run --project assignments/games102 --with pytest \
  pytest assignments/games102/tests -q
```

Regenerate the GAMES102 artifacts after the tests:

```sh
uv run --project assignments/games102 \
  python -m games102.artifacts --output /tmp/games102-results
```

Use an empty `/tmp/games102-results` directory so an old result cannot masquerade as a new run.

## Assignment Lab Map

### Toolchain warm-up: GAMES002

| Artifact | Runnable exercise | Why it matters server-side | Acceptance evidence |
|---|---|---|---|
| [HW1 — file automation](../../assignments/games002/hw1-file-automation/README.md) | Generate and copy 100 files, then prove byte identity | Deployment, patching, and asset ingestion are data pipelines; counts alone do not prove correctness | Script completes with 100 source/100 destination files and matching bytes |
| [HW2 — build and sorting benchmark](../../assignments/games002/hw2-build-and-benchmark/README.md) | Clean-build Release, run CTest, compare sort timing | Build mode and benchmark design affect capacity claims just as they do engine claims | CMake build and CTest pass; timing output is finite and ordered |
| [HW3 — mesh simplification](../../assignments/games002/hw3-mesh-simplification/README.md) | Run `simplify.py --verify` and inspect retained topology | LOD is a bandwidth/CPU budget decision expressed through geometry | Verification rejects malformed topology and confirms reduction |
| [HW4 — physics animation](../../assignments/games002/hw4-physics-animation-report/README.md) | Produce the PVD sequence and inspect it when ParaView is available | Time-series simulation output resembles replay/telemetry streams | Portable sequence tests pass; ParaView UI remains an optional local gate |

### Graphics foundation: GAMES101

| Artifact | Runnable exercise | Why it matters server-side | Acceptance evidence |
|---|---|---|---|
| [HW0 — transformations](../../assignments/games101/hw0/README.md) | Transform the supplied point/vector and predict the result before running | Coordinate space is a schema; silently mixing spaces is like mixing incompatible API units | Portable assertions and native transformation executable pass |
| [HW1 — model/view/projection](../../assignments/games101/hw1/README.md) | Render at a fixed rotation and trace one vertex through all spaces | Servers still reason about world, local, navigation, and replication frames | Matrix tests and deterministic triangle image pass |
| [HW2 — rasterization/z-buffer](../../assignments/games101/hw2/README.md) | Swap triangle order and show that depth, not submission order, wins | Conflict resolution must be an explicit invariant, not incidental ordering | Coverage, interpolation, and depth tests plus native image pass |
| [HW3 — shader pipeline](../../assignments/games101/hw3/README.md) | Compare normal, texture, bump, and displacement outputs | Pipeline stages are typed services with strict input/output contracts | Shader equations, finite pixels, and native Phong evidence pass |
| [HW4 — Bézier curve](../../assignments/games101/hw4/README.md) | Sample the same curve uniformly in parameter and approximately in distance | Snapshot interpolation and movement paths require a declared time/space parameter | de Casteljau/end-point invariants and rendered curve pass |
| [HW5 — intersections](../../assignments/games101/hw5/README.md) | Construct hit/miss/tangent rays and explain epsilon choices | Ray and shape queries underpin hit validation, visibility, and spatial gameplay | Intersection edge cases and native render pass |
| [HW6 — BVH](../../assignments/games101/hw6/README.md) | Compare brute-force and BVH hits over the same seeded rays | Relevancy, collision broad phase, and world queries all trade index cost for query cost | BVH matches brute force and produces deterministic bunny output |
| [HW7 — path tracing](../../assignments/games101/hw7/README.md) | Run twice with seed 101; compare bytes, then change only the seed | Seed/build/input capture is the basis of reproducible incident replay | Monte Carlo/PDF tests and seeded Cornell-box hash pass |
| [HW8 — mass-spring rope](../../assignments/games101/hw8/README.md) | Compare Euler and Verlet at a fixed `dt`; identify the stable range | An authoritative tick is a numerical method, not merely a timer callback | Constraint/fixed-step tests and native smoke screenshot pass |
| [Final — server-state visualizer](../../assignments/games101/final-authoritative-dedicated-server-visualizer/README.md) | Run the native `--probe` and trace authoritative versus presentation state | This is the direct bridge from a simulation tick to client observation | Tests, CTest, and native probe all pass |

### Geometry and asset processing: GAMES102

| Artifact | Runnable exercise | Why it matters server-side | Acceptance evidence |
|---|---|---|---|
| [HW1 — data fitting](../../assignments/games102/hw1/README.md) | Fit clean/noisy data with and without regularization | Metrics, prediction, and content preprocessing need bias/variance judgment | Coefficients and error metrics reproduce deterministically |
| [HW2 — RBF fitting](../../assignments/games102/hw2/README.md) | Fit a nonlinear target and vary center count | Capacity and generalization matter in bot, telemetry, and approximation systems | Loss falls and generated metrics match the checked record |
| [HW3 — parametric curve](../../assignments/games102/hw3/README.md) | Compare uniform, chordal, and centripetal parameters | Movement interpolation changes when the parameterization contract changes | Endpoint and parameter monotonicity tests pass |
| [HW4 — spline editor](../../assignments/games102/hw4/README.md) | Insert/move control points and verify local support | Tool edits need deterministic serialization and bounded invalidation | Cubic continuity/locality tests and artifact generation pass |
| [HW5 — subdivision curves](../../assignments/games102/hw5/README.md) | Apply multiple refinement levels and track vertex growth | Progressive detail is a compute/memory/bandwidth policy | Mask, endpoint, and refinement-size invariants pass |
| [HW6 — local minimal surface](../../assignments/games102/hw6/README.md) | Relax an interior patch while pinning its boundary | Local iterative repair resembles bounded world-state maintenance | Boundary remains fixed and energy decreases |
| [HW7 — global minimal surface](../../assignments/games102/hw7/README.md) | Solve the sparse system and compare with local iteration | Batch/offline global optimization has different latency and failure semantics | Residual and parameterization validity tests pass |
| [HW8 — Lloyd CVT](../../assignments/games102/hw8/README.md) | Run seeded Lloyd iterations and plot cell movement | Spatial sharding and spawn distribution need load-aware partitions | Deterministic clipped cells and decreasing energy pass |
| [HW9 — QEM simplification](../../assignments/games102/hw9/README.md) | Simplify to two target ratios and inspect rejected collapses | LOD/relevancy decisions must preserve topology and gameplay silhouettes | Topology-checked target reduction and deterministic metrics pass |
| [HW10 — reconstruction](../../assignments/games102/hw10/README.md) | Estimate normals, fit an implicit field, extract a surface | Runtime worlds often consume derived assets built from noisy source data | Finite oriented normals, field, and mesh extraction tests pass |

## Acceptance Protocol

For every artifact, preserve four layers of evidence:

1. **Invariant:** state what must remain true—depth order, unit quaternion, boundary pins, topology, residual, or deterministic seed.
2. **Portable run:** execute the course suite and save the failing input if it breaks.
3. **Original run:** where supported, run the native framework and capture its command, version, output hash, and image or metrics.
4. **Server translation:** write one paragraph naming authoritative state, derived presentation, tick/job boundary, and the metric that would page an operator.

Visual similarity is not sufficient. A good completion note includes the command, result location, one invariant, and one failure you deliberately triggered.

## macOS, Windows, and Data Boundary

- GAMES002 HW1–HW3 and all ten GAMES101 original lanes are verified on macOS; HW4's ParaView inspection is `not_run` because ParaView is not installed.
- All ten GAMES102 numerical implementations run on Apple Silicon. The recovered Utopia targets for HW1 and HW3–HW7 require Windows/DirectX 12 and therefore remain external.
- GAMES102 HW2 and HW8–HW10 do not have a recovered official Utopia target. Their deterministic implementations satisfy the public algorithm prompts, but this is not a claim that an original UI ran.
- Checked images and metrics are evidence artifacts, not source datasets. Re-run generators into a fresh directory before comparing hashes.

## Reflection Questions

1. Which transforms can the server avoid sending because a client can derive them, and which transform is authoritative enough to validate gameplay?
2. Where would you place a BVH or spatial hash in a dedicated-server architecture, and what invalidates it?
3. How do fixed seeds help replay debugging, and where do floating-point backend differences still require tolerances?
4. Which GAMES102 operations belong in an offline asset build, at server startup, or inside a live tick? Defend each latency choice.
5. When does LOD affect only presentation, and when can geometry reduction change collision, navigation, or fairness?
6. What evidence distinguishes “the program drew something” from “the algorithm preserves its contract”?

## See Also

- [GAMES Assignment Completion Tracker](assignment-completion-tracker.md)
- [GAMES101 Foundations Study Guide](games101-foundations-study-guide.md)
- [Backend to Game-Backend Learning Path](backend-to-game-engine-learning-path.md)
- [Engine, Animation, and Graphics-Pipeline Assignment Workbook](engine-animation-pipeline-assignment-workbook.md)
