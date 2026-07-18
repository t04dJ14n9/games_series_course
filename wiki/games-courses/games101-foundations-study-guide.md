# GAMES101 Foundations Study Guide

> Sources: Lingqi Yan and GAMES, 2020
> Raw: [GAMES101 official course materials](../../raw/games-courses/games101-official-course-materials.md)
> Updated: 2026-07-13

## Overview

GAMES101 is the vocabulary bridge from general software engineering to spatial, visual, and simulated systems. Its twenty-two lectures move from transforms through rasterization, geometry, ray tracing, appearance, cameras, perception, animation, and numerical simulation. A game-backend learner should master the shared mathematical/world-model concepts, understand the client rendering pipeline at a systems level, and defer specialized rendering proofs until a role requires them.

## Priority Route

| Unit | Lectures | Depth for game backend | Learning check |
|---|---:|---|---|
| Coordinate systems and transforms | 1–4 | Deep | Derive local → world → view → clip transformations and explain why hierarchy order matters |
| Rasterization and visibility | 5–6 | Medium | Explain triangle sampling, depth buffering, aliasing, and the information the client needs |
| Shading and textures | 7–9 | Medium | Explain attributes, interpolation, materials, textures, and why assets carry multiple data channels |
| Geometry representations | 10–12 | Deep | Compare meshes, implicit forms, curves/surfaces, and mesh-processing needs |
| Ray tracing and light transport | 13–18 | Survey first | Explain acceleration structures, the rendering equation, sampling, and material appearance without reproducing every derivation |
| Cameras, light fields, color | 19–20 | Survey | Explain projection, lens/camera assumptions, and color-space mistakes that affect assets/screenshots |
| Animation and simulation | 21–22 | Deep | Explain kinematics, particle systems, ODE integration, rigid bodies, and fluids at an architectural level |

## What to Implement

### Exercise 1: Transform Hierarchy

Create a small C++ program with entities containing parent ID, local transform, and cached world transform. Update parents before children, detect cycles, and measure the cost of recomputing all transforms versus dirty propagation.

Backend connection: this resembles a dependency graph more than a relational join. Ordering, invalidation, and cache locality dominate.

### Exercise 2: Fixed-Step Simulation Loop

Implement a particle under gravity with explicit Euler, semi-implicit Euler, and a fixed timestep accumulator. Inject a slow frame and compare trajectories.

Backend connection: throughput is not enough; temporal stability and worst-case tick duration matter.

### Exercise 3: Spatial Query Boundary

Implement a simple uniform grid or bounding-volume hierarchy for objects. Query nearby objects and record how results would feed collision, replication relevancy, AI perception, and rendering culling.

Backend connection: one spatial index serves multiple consumers, but each consumer needs different correctness and staleness guarantees.

## Questions to Carry into Unreal

- Which coordinate space is this value expressed in?
- Is the transform authoritative, predicted, interpolated, or cosmetic?
- Does the object need collision geometry, render geometry, navigation geometry, or all three?
- Which update is fixed-step and which is frame-dependent?
- Can the result be derived locally, or must it be replicated?
- What spatial index or acceleration structure supplies the query?

## Completion Standard

You are ready for GAMES104 when you can draw the transform pipeline, explain a frame/tick loop, describe mesh/texture/material roles, and reason about numerical integration without treating the engine as a black box.

## See Also

- [Backend to Game-Backend Learning Path](backend-to-game-engine-learning-path.md)
- [GAMES104 Game-Engine Study Guide](games104-game-engine-study-guide.md)
- [Geometry, Imaging, and Numerical Track](geometry-imaging-and-numerical-track.md)
