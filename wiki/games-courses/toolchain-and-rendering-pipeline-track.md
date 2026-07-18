# GAMES Toolchain and Rendering-Pipeline Track

> Sources: GAMES001/002/003/106 instructors, Unknown
> Raw: [GAMES001](../../raw/games-courses/games001-official-course-materials.md); [GAMES002](../../raw/games-courses/games002-official-course-materials.md); [GAMES003](../../raw/games-courses/games003-official-course-materials.md); [GAMES106](../../raw/games-courses/games106-official-course-materials.md)
> Updated: 2026-07-13

## Overview

This track supplies the supporting skills that make the core courses usable: mathematical refreshers, development/build tools, research habits, and the modern GPU drawing pipeline. For an experienced backend developer, GAMES002 is immediate and practical; GAMES001 should be demand-driven; GAMES003 improves evidence-based learning; GAMES106 is a client/engine specialization after GAMES101 and GAMES104.

## GAMES001: Math as a Reference, Not a Gate

Prioritize linear algebra, transformations, probability, interpolation, differential equations, and optimization. Pull in Fourier/spherical harmonics or differential geometry when a rendering, animation, or geometry lecture needs them. Do not postpone engine work until the entire mathematics course is complete.

## GAMES002: Immediate Workflow Upgrade

Apply each topic directly to Unreal work:

- Shell and remote tools: reproducible build/server commands and log collection.
- Git: large repositories, submodules/dependencies, bisecting, and clean change isolation.
- Compilers/package environments: understand build targets, link failures, symbols, and platform toolchains.
- Editors/debuggers: attach to client and dedicated-server processes; inspect threads and stacks.
- 3D/simulation tools: inspect assets and reproduce content-pipeline issues.

Output: a one-command local dedicated-server runbook plus a troubleshooting checklist.

## GAMES003: Research Habits for Engine Work

Use the course to avoid cargo-cult architecture:

- Turn a vague performance claim into a measurable hypothesis.
- Read primary documentation/papers before copying an implementation.
- Record hardware, build configuration, input scene, and profiler method.
- Distinguish an anecdote from a repeatable result.
- Write concise experiment reports that another engineer can reproduce.

## GAMES106: Pipeline Specialization

The course treats the graphics pipeline as a system that accepts geometry, textures, and shader programs and produces pixels. Study it after GAMES101. Prioritize pipeline stages, resource/command organization, synchronization, performance analysis, geometry simplification, texture generation/compression, shader optimization, and LOD.

For server work, the payoff is understanding why clients need stable object identity, coherent transforms, predictable streaming, and bounded update churn. For rendering-engine work, complete the Vulkan framework assignments.

## Cross-Track Project

Profile one Lyra scene end to end:

1. Record server tick, client game thread, render thread, and GPU frame separately.
2. Change one variable—actor count, replication frequency, material complexity, or LOD—and repeat.
3. Explain causality across threads instead of attributing every frame issue to “the server” or “the GPU.”
4. Preserve commands, build configuration, and captures so the experiment is repeatable.

## See Also

- [Backend to Game-Backend Learning Path](backend-to-game-engine-learning-path.md)
- [GAMES101 Foundations Study Guide](games101-foundations-study-guide.md)
- [GAMES202 Real-Time Rendering Study Guide](games202-realtime-rendering-study-guide.md)
- [GAMES104 Game-Engine Study Guide](games104-game-engine-study-guide.md)
