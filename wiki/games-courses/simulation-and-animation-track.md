# GAMES Simulation and Animation Track

> Sources: GAMES103 instructors, Unknown; GAMES105 instructors, 2022; GAMES201 instructors, 2020; GAMES401 instructors, 2023
> Raw: [GAMES103](../../raw/games-courses/games103-official-course-materials.md); [GAMES105](../../raw/games-courses/games105-official-course-materials.md); [GAMES201](../../raw/games-courses/games201-official-course-materials.md); [GAMES401](../../raw/games-courses/games401-official-course-materials.md); [recovery notes](../../raw/games-courses/2026-07-13-games-course-ingest-recovery-notes.md)
> Updated: 2026-07-13

## Overview

This track combines physics-based animation, character animation/control, advanced physics-engine implementation, and PeriDyno's GPU simulation architecture. It is the right specialization for games whose backend must own collision, vehicles, destruction, fluids, articulated characters, or other simulation-heavy rules. Begin with GAMES103; choose GAMES105 for characters or GAMES201/401 for solver/engine depth.

## Course Selection

| Course | Choose it when | Key topics |
|---|---|---|
| GAMES103 | You need a rigorous first physics course | Vector/tensor calculus, rigid dynamics/contact, cloth, PBD/PD, FEM, collision, waves, Eulerian fluids, SPH |
| GAMES105 | Characters and locomotion dominate | Forward/inverse kinematics, keyframes, data/learning-based animation, skinning, articulated bodies, control, trajectory optimization, RL |
| GAMES201 | You want to implement solvers | Taichi, Lagrangian/Eulerian views, elasticity/FEM, Poisson solvers, fluids, MPM, simulation projects |
| GAMES401 | You want GPU physics-engine architecture | CUDA, geometry tools, rigid bodies, SPH, peridynamics, PeriDyno extension, Vulkan compute, CAE/FEM |

## Recommended Orders

### Authoritative multiplayer physics

GAMES103 lectures 1–4 → 9 → selected 5–8 → GAMES104 online lectures 18–20 → a fixed-step networked prototype.

Focus on timestep, collision/contact, stability, authority, replication, prediction, rollback feasibility, and nondeterminism across hardware/platforms.

### Character and gameplay animation

GAMES101 lectures 21–22 → GAMES105 lectures 1–9 → GAMES104 animation/gameplay lectures → lectures 10–12 only when control/RL matters.

Separate the authoritative capsule/gameplay state from presentation skeletons and animation graphs.

### Physics-engine implementation

GAMES103 full course → GAMES201 → GAMES401. Use GAMES201 for compact solver experimentation and GAMES401 for a larger modular GPU engine.

## Multiplayer Questions the Courses Do Not Let You Ignore

- Is the simulation bitwise deterministic across target platforms?
- If not, which state is authoritative and how are errors corrected?
- What is the fixed simulation step, and how many substeps fit the server budget?
- Which collision shapes are server-required and which visual meshes are client-only?
- Can a client predict the system cheaply enough to hide latency?
- What is the rewind/rollback state size and history duration?
- Which outcomes are gameplay-critical versus cosmetic?
- How do late joins reconstruct current simulation state?

## Practical Capstone

Build a small authoritative rigid-body or projectile interaction:

1. Run a fixed-step server simulation.
2. Predict locally on one client.
3. Send timestamped input rather than client-authored final state.
4. Validate input and apply it on the server.
5. Replicate snapshots and reconcile client error.
6. Plot server tick cost, correction magnitude, and bandwidth under artificial latency/loss.

The capstone matters more than completing every fluid/FEM derivation for a backend role.

## See Also

- [GAMES104 Game-Engine Study Guide](games104-game-engine-study-guide.md)
- [Backend to Game-Backend Learning Path](backend-to-game-engine-learning-path.md)
- [Geometry, Imaging, and Numerical Track](geometry-imaging-and-numerical-track.md)
