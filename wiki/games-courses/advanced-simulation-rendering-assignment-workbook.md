# Advanced Simulation and Rendering Assignment Workbook

> Sources: GAMES201, GAMES202, GAMES301, and GAMES401 instructors, Unknown; local assignment verification reports, 2026-07-16
> Raw: [GAMES201](../../raw/games-courses/games201-official-course-materials.md); [GAMES202](../../raw/games-courses/games202-official-course-materials.md); [GAMES301](../../raw/games-courses/games301-official-course-materials.md); [GAMES401](../../raw/games-courses/games401-official-course-materials.md)
> Updated: 2026-07-16

## Overview

This workbook covers the specialization layer: advanced simulation (GAMES201), frame-state and lighting pipelines (GAMES202), geometric parameterization (GAMES301), and CUDA/PeriDyno execution (GAMES401). A game-backend engineer should not try to master every derivation before extracting the systems lessons: fixed state transitions, conservation and residuals, offline caches, frame-local data dependencies, history validation, workload partitioning, and hardware-specific evidence.

Complete the core route first. Then choose assignments by product need: physics-heavy worlds favor GAMES201/401, rendering-platform collaboration favors GAMES202, and world/asset pipelines favor GAMES301. Exact states and platform commands live in the [assignment tracker](assignment-completion-tracker.md).

## Prerequisites

- GAMES101 transforms, rasterization, ray tracing, and fixed-step simulation.
- Basic calculus, linear algebra, probability, numerical integration, and sparse linear systems.
- Python/NumPy; C++/CMake for native tools; shader literacy for GAMES202; CUDA concepts for GAMES401.
- A clear evidence vocabulary: deterministic oracle, original framework, synthetic fixture, real dataset, captured frame, and external hardware gate are not interchangeable.

## Recommended Order

| Stage | Artifacts | Systems lesson |
|---|---|---|
| 1. Stable state transitions | GAMES201 HW0, HW1, final | Fixed substeps, implicit solves, transfer state, conservation, replay |
| 2. Frame dataflow | GAMES202 HW0–HW3 | Typed passes, visibility/transport caches, G-buffers, frame-local dependencies |
| 3. Approximation contracts | GAMES202 HW4–HW5 | Energy preservation, noisy signals, temporal identity/history rejection |
| 4. Geometry preprocessing | GAMES301 HW1–HW4 | Boundary conditions, distortion objectives, nonlinear/global solves |
| 5. Hardware specialization | GAMES201 topology optimization, GAMES401 HW1/final | Cross-architecture builds, parallel primitives, GPU-only validation |

## Run the Baseline Gates

```sh
uv run --with pytest --with numpy --with scipy --with pillow \
  pytest assignments/games201/tests/test_games201.py -q

PYTHONDONTWRITEBYTECODE=1 uv run --python 3.12 \
  --with pytest --with numpy --with pillow \
  pytest -q assignments/games202/tests

PYTHONDONTWRITEBYTECODE=1 uv run --with pytest --with numpy --with pillow \
  pytest assignments/games301/tests -q

PYTHONDONTWRITEBYTECODE=1 uv run --with pytest --with numpy --with pillow \
  pytest assignments/games401/tests/test_games401.py -q
```

Run each suite twice when investigating nondeterminism. Compare result trees or machine-readable JSON, not terminal success alone.

## Assignment Lab Map

### GAMES201 — simulation and solvers

| Artifact | Runnable exercise | Why it matters server-side | Acceptance evidence |
|---|---|---|---|
| [HW0 — Taichi warm-up](../../assignments/games201/hw0-taichi/README.md) | Run 120 headless steps on `--arch gpu`, then compare frame/metrics with a second run | A GPU job still needs named inputs, architecture, step count, and replay evidence | Taichi 1.7.4 selects Metal on Apple M3 Pro; metrics and frame hash are recorded |
| [HW1 — implicit integrator](../../assignments/games201/hw1-implicit-integrator/README.md) | Compare explicit and backward Euler as stiffness and `dt` increase | Server tick rates are numerical-stability choices, not only scheduling choices | Convergence/stability tests pass in the deterministic numerical lane |
| [Topology optimization](../../assignments/games201/topopt/README.md) | Run six FEM/CG iterations and inspect residual/objective progression | Offline world/asset jobs need convergence, checkpoint, and architecture provenance | Original legacy framework cross-builds x86_64 and passes through Rosetta with logs/JSON |
| [Final — MLS-MPM engine](../../assignments/games201/final-physics-engine/README.md) | Run 36 headless Metal steps and trace P2G, grid update, G2P, and deformation state | This is an authoritative-state machine with scratch grids and publishable snapshots | Mass, partition, determinant, motion, finiteness, determinism, and frame hash pass |

### GAMES202 — real-time rendering as stateful dataflow

| Artifact | Runnable exercise | Why it matters server-side | Acceptance evidence |
|---|---|---|---|
| [HW0 — Blinn–Phong](../../assignments/games202/hw0/README.md) | Trace positions, normals, lights, and camera into one shaded pixel | Coordinate/unit contracts are as strict as API schemas | CPU equation tests, GLSL validation, and error-free WebGL capture pass |
| [HW1 — PCF/PCSS shadows](../../assignments/games202/hw1/README.md) | Vary blocker/filter radius and explain the two-pass dependency | A shadow map is a frame-local materialized view with filtered lookup semantics | Visibility oracles, six GLSL stages, and WebGL capture pass |
| [HW2 — PRT](../../assignments/games202/hw2/README.md) | Generate transport, run the native scene twice, compare bytes | Expensive offline work produces a compact read-optimized runtime cache | Clean Nori build, deterministic light/transport/render records, and viewer evidence pass |
| [HW3 — screen-space GI](../../assignments/games202/hw3/README.md) | Trace the G-buffer and ray-march DAG; force a miss and explain fallback | Frame graphs resemble typed DAG pipelines with scoped intermediate state | Hit/estimator oracle, twelve GLSL stages, and error-free WebGL capture pass |
| [HW4 — Kulla–Conty](../../assignments/games202/hw4/README.md) | Rebuild MC and importance-sampled LUTs; run a white-furnace check | Preserve a global invariant even when each local approximation is lossy | Four native tools reproduce byte-identically; energy and browser comparison gates pass |
| [HW5 — real-time denoising](../../assignments/games202/hw5/README.md) | Reproject a moving object's history; trigger disocclusion and reset | This is stateful stream processing with identity, history validity, and rejection rules | Spatial/temporal quality tests and native synthetic CTest pass; genuine dataset is absent |

### GAMES301 — parameterization and geometry jobs

| Artifact | Runnable exercise | Why it matters server-side | Acceptance evidence |
|---|---|---|---|
| [HW1 — Tutte/Floater](../../assignments/games301/hw1/README.md) | Parameterize the recovered cat-head mesh and inspect flips/distortion | Asset jobs must validate boundary assumptions before publishing derived data | Deterministic sample metrics, boundary, orientation, and finite-coordinate tests pass |
| [HW2 — symmetric Dirichlet](../../assignments/games301/hw2/README.md) | Optimize distortion and observe line-search rejection | Nonlinear jobs need monotonic objectives, iteration limits, and failure records | Element/objective/gradient and deterministic-result checks pass |
| [HW3 — free-boundary](../../assignments/games301/hw3/README.md) | Remove the fixed boundary and compare scale/null-space handling | Underconstrained jobs can “succeed” numerically while producing unusable state | Gauge, convergence, orientation, and sample-result checks pass |
| [HW4 — Boundary First Flattening](../../assignments/games301/hw4/README.md) | Solve target boundary curvature, then embed the interior | Multi-stage pipelines must retain compatible intermediate contracts | Curvature/closure/Yamabe/embedding invariants and sample metrics pass |

### GAMES401 — parallel/CUDA physics

| Artifact | Runnable exercise | Why it matters server-side | Acceptance evidence |
|---|---|---|---|
| [HW1 — CUDA duplicate removal](../../assignments/games401/homework1/README.md) | Trace sort, run-head flags, reduction, exclusive scan, and scatter on adversarial inputs | These parallel primitives also appear in batching, compaction, visibility, and GPU services | Portable stage-by-stage oracle passes; pinned original CUDA build/run is external |
| [Final — PeriDyno simulation](../../assignments/games401/final-simulation/README.md) | Read the overlay and smoke contract, then run it on a compatible NVIDIA host | GPU simulation deployment requires source revision, driver/device, build, and runtime evidence | Portable integration tests pass; original PeriDyno target awaits NVIDIA Linux/Windows |

## Original and Evidence Commands

```sh
# GAMES201: genuine Taichi/Metal lanes
uv run --python 3.12 --with taichi --with numpy \
  python assignments/games201/hw0-taichi/taichi_app.py \
  --arch gpu --headless --steps 120
uv run --python 3.12 --with taichi --with numpy \
  python assignments/games201/final-physics-engine/taichi_app.py \
  --arch gpu --headless --steps 36

# GAMES201: preserved legacy topology-optimization framework
bash assignments/games201/topopt/verify_original.sh

# GAMES202: run each preserved original lane/evidence gate
bash assignments/games202/verify_browser_evidence.sh hw0
bash assignments/games202/verify_browser_evidence.sh hw1
bash assignments/games202/hw2/verify_original.sh
bash assignments/games202/verify_browser_evidence.sh hw3
bash assignments/games202/hw4/verify_original.sh

# GAMES401: run only on compatible NVIDIA Linux/Windows
bash assignments/games401/verify_nvidia.sh
```

For GAMES202 HW5, configure/build the native denoiser and run CTest as documented in its [README](../../assignments/games202/hw5/denoiser/README.md). This validates the C++ algorithm on a synthetic fixture; it cannot substitute for the missing password-gated EXR/matrix sequence.

## Acceptance Protocol

For numerical and GPU work, attach a compact evidence envelope:

- source revision and asset/dataset identity;
- OS, architecture, compiler/runtime, GPU, driver/API translation layer;
- deterministic seed, timestep, iteration count, resolution, and quality settings;
- invariant/residual/error thresholds and whether they are absolute or tolerance-based;
- output hash, metrics JSON, and validation/build logs;
- a truthful lane label: portable oracle, original framework, synthetic fixture, real dataset, or external requirement.

Then write the backend interpretation: which job/tick owns the state, how it is partitioned, what can be retried, what must be deterministic, and which result is safe to publish to clients.

## macOS, NVIDIA, Windows, and Data Boundary

- **GAMES201:** Taichi executes through Metal on Apple Silicon. The topology-optimization framework is preserved as x86_64 and verified through Rosetta. HW1 has no separate official runner.
- **GAMES202:** WebGL HW0/HW1/HW3 and HW4's comparison page execute through the browser's Metal-backed stack; native HW2/HW4 tools build with AppleClang. HW5's synthetic C++ CTest passes, but the official EXR/matrix sequence is password-gated and absent.
- **GAMES301:** all four portable numerical lanes and the recovered cat-head sample run on macOS. The original Qt/OpenGL viewer needs Qt 5; the interrupted dependency install means it remains `not_run`. A formula smoke is not promoted to an original viewer pass.
- **GAMES401:** Apple Silicon cannot execute CUDA. The portable NumPy oracle tests semantics, while `verify_nvidia.sh` must run on compatible NVIDIA Linux/Windows hardware for an original pass.
- **Cross-platform floating point:** exact bytes are expected only where the verifier declares them. GPU atomic/reduction ordering may require bounded numerical tolerances across Metal and CUDA.

## Reflection Questions

1. Which simulation state is durable, authoritative in memory, scratch, derived for rendering, or safe to recompute?
2. How would you checkpoint or shard an MLS-MPM or topology-optimization job without changing its numerical contract?
3. Map a GAMES202 frame graph to a backend DAG: which resources are immutable inputs, caches, transient tables, and history stores?
4. Which identifiers and rejection rules make temporal denoising analogous to stateful stream processing?
5. What evidence would let you compare Metal and CUDA results honestly when exact reduction order differs?
6. Which GAMES301 jobs belong in artist tooling, CI asset builds, server startup, or live runtime—and what budget justifies each placement?
7. Why is a synthetic CTest valuable even when a genuine dataset is missing, and what claim must it avoid?

## See Also

- [GAMES Assignment Completion Tracker](assignment-completion-tracker.md)
- [GAMES202 Real-Time Rendering Study Guide](games202-realtime-rendering-study-guide.md)
- [Simulation and Animation Track](simulation-and-animation-track.md)
- [Geometry, Imaging, and Numerical Track](geometry-imaging-and-numerical-track.md)
- [Engine, Animation, and Graphics-Pipeline Assignment Workbook](engine-animation-pipeline-assignment-workbook.md)
- [Backend to Game-Backend Learning Path](backend-to-game-engine-learning-path.md)
