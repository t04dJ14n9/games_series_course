# GAMES103 physics assignments

This directory contains two complementary implementations of the four official
GAMES103 assignments:

- `UnityProject/Assets/GAMES103/HW1` through `HW4` preserve the completed
  official starter scripts and their Unity GUID metadata. The public repository
  omits imported scenes, meshes, materials, and packages; restore those through
  [`../SOURCE_MATERIALIZATION.md`](../SOURCE_MATERIALIZATION.md) before opening
  the original scenes.
- `headless-oracles/games103` contains deterministic NumPy references that expose
  the same equations without requiring a renderer or Unity installation.

The portable lane is an executable numerical oracle, not a replacement for the
official scenes. Use it to debug invariants first, then compare the corresponding
Unity scene once its assets are materialized and an editor is available.

## Architecture for a backend engineer

The project is deliberately split like a service with a domain layer and an adapter:

```text
Input / Unity scene
        |
        v
HW1-HW4 MonoBehaviour adapter  -> owns controls, GameObjects, meshes, file loading
        |
        v
Games103Physics core           -> deterministic state transition / numerical solve
        |
        v
positions, velocities, forces  -> authoritative simulation state
        |
        v
Mesh vertices / Transform      -> presentation projection
```

Start with `UnityProject/Assets/GAMES103/Core/Games103Physics.cs`. Its methods are
side-effect-free except for explicitly supplied arrays, so the EditMode tests can
exercise equations without loading a scene. Then read each `HW*` adapter to see how
input and Unity assets are translated into core state. In a networked game, the
server's fixed simulation tick occupies the same boundary as the core call; a client
interpolates snapshots instead of treating rendered transforms as authoritative.

The course starters use a fixed numerical `dt` from `Update` (and explicit
substeps where needed). A production backend should drive those transitions from a
fixed authoritative tick, attach a tick number and input sequence to every update,
and keep rendering interpolation outside the simulation.

## Assignment map

### HW1 — rigid body and shape matching

- `Rigid_Bunny.cs` computes mass and body-space inertia, advances linear and
  angular state, and applies averaged plane-contact impulses for the floor and wall.
- `Rigid_Bunny_by_Shape_Matching.cs` advances one particle per mesh vertex, handles
  particle/plane collision, recovers the least-squares rigid pose with Horn's
  quaternion method, and projects the mesh back to that pose.
- Open `Assets/GAMES103/HW1/bunny.unity`. The impulse implementation is enabled by
  default and the shape-matching component is disabled; enable exactly one to compare
  them. Press `L` to launch and `R` to reset.

Key invariants: unit quaternion, world-space inverse inertia, non-negative normal
impulse, and shape matching invariant under a global rigid transform.

### HW2 — PBD and implicit cloth

- `PBD_model.cs` predicts vertices under gravity, performs Jacobi distance-constraint
  projection with velocity feedback, preserves vertices 0 and 20 as pins, and
  projects penetrations to the draggable sphere.
- `implicit_model.cs` minimizes inertia, gravity, and spring energy with the prompt's
  diagonal step and Chebyshev acceleration, then updates velocity from the solved
  displacement and handles the same sphere collision.
- Open `Assets/GAMES103/HW2/cloth.unity`. The implicit component is enabled by
  default and PBD is disabled; enable exactly one. Drag the sphere with the left
  mouse button. Dragging away from it rotates the camera.

Key invariants: pinned vertices never move, each spring contributes equal and
opposite gradients, and the implicit gradient matches a finite-difference energy
derivative.

### HW3 — tetrahedral StVK FEM

- `FVM.cs` loads the official TetGen `.node`/`.ele` data relative to
  `Application.dataPath`, precomputes inverse rest matrices, evaluates Green strain
  and St. Venant-Kirchhoff stress, scatters nodal forces, smooths velocities over
  tetrahedron neighbors, and resolves floor contact.
- Open `Assets/GAMES103/HW3/Scenes/SampleScene.unity`. Press `Space` for an upward
  velocity impulse.

Key invariants: zero elastic energy at rest and under rigid rotation, internal forces
sum to zero, and force is the negative derivative of elastic energy.

### HW4 — shallow waves and block coupling

- `wave_motion.cs` advances a Neumann-boundary height field, adds deterministic
  zero-volume drops, constructs obstacle masks from the official Cube and Block,
  solves the masked pressure Poisson system with conjugate gradients, updates water
  height, and includes an experimental pressure-feedback approximation for the Cube.
  That optional feedback uses a scalar angular response and an axis-aligned underside,
  so it is not claimed as complete two-way rigid-body coupling for a rotated block.
- Open `Assets/GAMES103/HW4/Scenes/SampleScene.unity`. Press `R` to add a ripple;
  drag Cube or Block with the left mouse button.

Key invariants: a constant field remains constant, injected drops have zero total
volume, the pressure residual converges, and cells outside the obstacle mask have
zero pressure.

## Portable verification

From the repository root:

```sh
PYTHONDONTWRITEBYTECODE=1 uv run --with pytest --with numpy \
  pytest assignments/games103/tests -q

PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover \
  -s assignments/games103/UnityProject/Tools -p 'test_*.py' -v

PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=assignments/games103/headless-oracles \
  python3 -m games103.generate --output /tmp/games103-results
```

The generator retains full precision for simulation and acceptance tests, but
canonicalizes the human-facing metric JSON to 12 significant digits before writing.
This removes backend-dependent last-bit reduction noise without changing any solver
state. `test_games103_reproducibility.py` runs the complete generator through both
the standalone Homebrew Python/OpenBLAS environment and the uv Python/Accelerate
environment on this host, then requires identical SHA-256 maps for both fresh trees
and `results/`.

The first suite checks finite-difference gradients, rigid invariance, contact,
cloth pins and stretch, zero-volume waves, pressure residuals, deterministic JSON,
and byte-identical PNGs. The static Unity-project suite audits every published
starter script for unresolved placeholders, validates required algorithm wiring,
checks C# delimiter balance, and verifies official `.meta` GUIDs. When all four
optional scenes are materialized, it additionally verifies their GUID bindings;
a partial scene set is rejected.

## Original Unity runtime

The project is pinned to Unity `2022.3.74f1` (`f81e190e19ca`) and includes Unity Test
Framework `1.1.33`. With that editor installed at Unity Hub's default macOS location,
run the EditMode suite with:

```sh
"/Applications/Unity/Hub/Editor/2022.3.74f1/Unity.app/Contents/MacOS/Unity" \
  -batchmode -nographics \
  -projectPath "$PWD/assignments/games103/UnityProject" \
  -runTests -testPlatform EditMode \
  -testResults "$PWD/assignments/games103/UnityProject/TestResults.xml" \
  -logFile "$PWD/assignments/games103/UnityProject/unity-editmode.log" -quit
```

On the current macOS host this command has **not** run. Unity Hub reports no installed
editors, and its availability check for the exact ARM64 editor package redirected to
`download.unitychina.cn` and returned HTTP 404 (`NoSuchKey`, no fallback). The static
and portable checks above pass, but they do not establish Unity compilation or scene
runtime correctness; original-runtime status remains `not_run` until the editor can be
installed and the command above succeeds.

## Common failure modes

- Mixing quaternion `xyzw` and `wxyz` order produces plausible but wrong rotations.
- Applying body-space inertia directly in world space makes contact depend on initial
  orientation.
- Updating PBD constraints in place makes behavior depend on edge order; Jacobi
  buffers remove that hidden nondeterminism.
- A signed or inverted tetrahedron makes the rest matrix singular or flips volume;
  validate rest assets before stepping.
- Zero-padding the outer water boundary leaks volume; mirrored edge samples enforce
  the intended Neumann condition.
- Variable wall-clock `deltaTime`, unordered containers, and unseeded randomness make
  replay divergence likely even when a single local run looks correct.
