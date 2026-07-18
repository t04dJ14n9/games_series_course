# TopOpt — SIMP compliance minimization with Q4 FEM

This directory contains two faithful lanes. `topopt.cpp` is the completed program from
the supplied 2018 `taichi.h` framework. `optimizer.py` is a portable numerical reference
that assembles and solves an actual bilinear-quadrilateral finite-element system. It
supports all official cases: MBB beam, cantilever, and bridge.

```sh
uv run --with numpy --with scipy python assignments/games201/topopt/main.py --boundary cantilever
bash assignments/games201/topopt/verify_original.sh
```

On Apple Silicon, the second command targets x86_64 because the unchanged 2018 header
contains x86 intrinsics, then runs the completed binary through Rosetta. Its bounded
verification mode executes six real FEM/CG/OC iterations and writes the density through
the original Taichi `Canvas`/PNG path; it does not substitute the Python solver.

## Derivation

Each element uses plane-stress Q4 stiffness `Kₑ=∫ BᵀDB dΩ`, evaluated by 2×2 Gauss
quadrature. SIMP interpolates stiffness as
`E(x)=E_min+xᵖ(E₀-E_min)`. Assembly produces `K(x)u=f`; compliance is
`c=fᵀu=Σ E(xₑ)uₑᵀKₑuₑ`. Its negative derivative is the positive material benefit
`bₑ=p(E₀-E_min)xₑ^(p-1)uₑᵀKₑuₑ`.

The assignment's filter replaces each sensitivity by a cone-weighted, density-weighted
neighborhood average. Optimality criteria then updates
`x' = clamp(x sqrt(b/λ), x-M, x+M, x_min, 1)`; bisection chooses `λ` so mean density is
the target volume fraction. This is a coupled optimization loop, not an image filter.

## Integration into a game-engine loop

Topology optimization is normally an offline tool job rather than a per-frame system.
Treat a run as a deterministic build: configuration and mesh are immutable inputs;
density, objective history, compiler/runtime versions, and hashes are outputs. A game
backend analogy is an idempotent batch worker with checkpoints. A tool server can stream
iteration metrics, but one owner must commit density state to avoid partially applied OC
updates. Replay/debugging starts from the same mesh, boundary case, and parameter record.

The resulting density becomes authored geometry only after meshing and validation. Do
not place an optimizer's mutable working array directly in runtime asset state.

## Verification

Tests check stiffness symmetry, positive semidefiniteness and rigid modes; exact boundary
sets; OC bounds, move and volume constraints; checkerboard suppression; genuine sparse
FEM solves; compliance reduction; and byte-repeatable outputs. The legacy C++ lane is
cross-compiled with Apple Clang/Cocoa, executed through Rosetta, and checked for converged
CG solves, falling compliance, conserved target volume, and a nontrivial original render.
Exact build/runtime/PNG evidence is kept in `verification/`. A focused regression requires
this lane whenever `arch -x86_64` is locally available.

## Failure modes

- Filtering density instead of sensitivity changes the supplied algorithm.
- Omitting density from filter weights produces a different assignment equation.
- A singular `K` usually means insufficient constraints or wrong node/DOF ordering.
- Mixing element order between `Kₑ`, assembly, and displacement extraction corrupts energy.
- Optimizing pixels without an FEM solve may look plausible but has no compliance meaning.
- Compiling the 2018 header as arm64 fails on `rdtsc`/`immintrin`; on Apple Silicon the
  supported local lane must explicitly target x86_64 and execute through Rosetta.

## Supplied-code provenance

`taichi.h` is byte-for-byte extracted from `raw/games-courses/assets/games201/topopt.zip`.
`topopt.cpp` starts from its supplied reference and completes OC, filtering, cantilever,
and bridge code while removing exercise placeholders. The raw archive remains unchanged.
