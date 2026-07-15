# Backend to Game-Backend Learning Path

> Sources: GAMES course family, Unknown; GAMES104 instructors, 2022
> Raw: [GAMES001](../../raw/games-courses/games001-official-course-materials.md); [GAMES002](../../raw/games-courses/games002-official-course-materials.md); [GAMES101](../../raw/games-courses/games101-official-course-materials.md); [GAMES103](../../raw/games-courses/games103-official-course-materials.md); [GAMES104](../../raw/games-courses/games104-official-course-materials.md); [GAMES106](../../raw/games-courses/games106-official-course-materials.md); [GAMES202](../../raw/games-courses/games202-official-course-materials.md)
> Updated: 2026-07-16

## Overview

The fastest transition is not to study all sixteen courses in numerical order. Preserve your backend strengths—distributed systems, state, failure handling, observability, security—and add the real-time mental model: a continuously simulated authoritative world, hard frame/tick budgets, replicated state, engine-owned object lifecycles, and asset/tool pipelines. The proposed eighteen-week path interleaves GAMES study with the local Unreal/Lyra project so every concept becomes operational knowledge.

## Mental-Model Translation

| Traditional backend concept | Game-engine / dedicated-server analogue | Important difference |
|---|---|---|
| Request/response handler | Frame or server tick | Work repeats under a fixed time budget even when no request arrives |
| Service/container lifecycle | Engine, world, game instance, subsystem lifecycle | Initialization order and teardown are tied to world travel and sessions |
| Domain entity/aggregate | Actor plus components or data-oriented entity | State participates in simulation, replication, collision, and relevancy |
| Database as durable truth | Authoritative in-memory world plus persistence service | The live match is usually memory-first; durable state is outside the hot tick |
| API call/message | RPC, replicated property, gameplay event | Direction, ownership, authority, reliability, and bandwidth are first-class |
| Eventual consistency | Prediction plus reconciliation | Divergence is intentionally hidden, then corrected against server authority |
| Worker pool | Task graph/job system | Dependencies and cache locality matter as much as throughput |
| Horizontal sharding | Match/session/zone/server fleet | Simulation boundaries affect gameplay visibility and handoff semantics |
| Schema migration | Asset/serialization/save versioning | Runtime objects and cooked assets must remain mutually compatible |
| APM and tracing | Frame profiler, network profiler, replay, server metrics | Averages are insufficient; spikes violate the player experience |

## Eighteen-Week Core Route

### Weeks 1–2: Toolchain and Math on Demand

- GAMES002: Linux/shell, Git, compilers/package management, editor/debugger workflow, and 3D tools.
- GAMES001: transformations, linear algebra, probability, differential equations, and optimization only where a later lecture exposes a gap.
- Deliverable: build the local Lyra target, identify client/editor/server targets, and write down the build/run/debug loop.

Exit test: explain the difference among source code, generated code, compiled modules, cooked content, and a packaged dedicated server.

### Weeks 3–6: GAMES101 Foundation

- Study lectures 1–12 and 21–22 carefully.
- Survey lectures 13–20 to learn rendering vocabulary; postpone deep Monte Carlo/path-tracing derivations unless targeting rendering.
- Deliverable: implement or diagram a transform hierarchy, a triangle-to-screen pipeline, and a fixed-step particle/rigid-body toy simulation.

Exit test: given a world transform, camera, projection, and tick rate, identify which computations belong to simulation, rendering, and networking.

### Weeks 7–12: GAMES104 as the Spine

Read in this order:

1. Lectures 1–3: engine layers, pipeline, world data organization.
2. Lectures 15–17: gameplay building blocks and AI.
3. Lectures 18–19: online-game architecture and synchronization.
4. Lecture 20: data-oriented programming and job systems.
5. Lectures 10–14: physics, effects, and toolchains.
6. Lectures 4–9 and 21–22 as client-side system context.

Deliverable: in your separate Unreal/Lyra workspace, annotate the Lyra startup path, authoritative gameplay flow, replication boundary, and deployment topology using its dedicated-server guide. That large project and guide are intentionally not redistributed in this course repository.

Exit test: for a player ability, describe input capture, client prediction, server validation, authoritative state mutation, replication, correction, and persistence/telemetry boundaries.

### Weeks 13–14: Physics Authority

- GAMES103 lectures 1–4 and 9: integration, rigid bodies, contacts, and collision handling.
- Learn fixed versus variable timestep, numerical stability, collision determinism limits, and why physics authority normally remains server-side.
- Deliverable: document which collisions must be authoritative, which can be cosmetic, and which state must be replicated rather than recomputed.

### Weeks 15–16: Client Constraints for Server Engineers

- GAMES106: pipeline overview, GPU synchronization, performance analysis, and LOD.
- GAMES202 lectures 1–2 and 14: the rendering pipeline and common industrial techniques.
- Deliverable: define network/update priorities for objects by visible impact, distance, gameplay importance, and client rendering cost.

The goal is cross-disciplinary judgment, not becoming a rendering engineer.

### Weeks 17–18: Specialize and Integrate

Choose one:

- Networked gameplay: revisit GAMES104 lectures 15–20 and build a two-client dedicated-server experiment.
- Physics-heavy game: continue GAMES103, then GAMES201 or GAMES401.
- Character-heavy game: GAMES105.
- Rendering/platform collaboration: GAMES106, then GAMES202.
- World/asset pipeline: GAMES102 and selected GAMES203/301.

Final deliverable: one vertical slice with a dedicated server, two clients, authoritative state, one predicted action, metrics, a failure/reconnect test, and a short architecture note.

## Assignment Consumption Loop

Use the lectures to form a model, then use the assignment layer to falsify it:

1. Pick the next row in the [Assignment Completion Tracker](assignment-completion-tracker.md) and read its platform/data boundary before running anything.
2. Choose the matching workbook: [GAMES101–102](games101-102-assignment-workbook.md), [engine/animation/graphics pipeline](engine-animation-pipeline-assignment-workbook.md), or [advanced simulation/rendering](advanced-simulation-rendering-assignment-workbook.md).
3. Predict one invariant and one failure mode, run the portable command, and inspect machine-readable evidence rather than accepting a picture alone.
4. Run the original framework only where the declared macOS environment supports it. Keep Windows/DirectX 12, legacy x86_64/Xcode, NVIDIA Vulkan, CUDA, Unity-version, Qt 5, and password-gated dataset claims explicitly pending until their own evidence exists.
5. Write a backend translation: authoritative versus derived state, tick/frame/job boundary, lifecycle, retry/replay behavior, and production metric.

This loop turns the 18-week route into observable progress while preventing a portable semantic oracle from being mistaken for a hardware- or dataset-specific result.

## Reading Protocol for Every Lecture

Use a four-pass loop:

1. Preview the slide headings and write three questions.
2. Watch or read once without detailed notes; capture only the system boundary and data flow.
3. Re-read the relevant slides while mapping each concept to Unreal/Lyra types or server operations.
4. Produce one artifact: a diagram, experiment, profiler capture, code trace, or flashcard set.

Do not count passive video time as completion. A lecture is complete when you can explain its state, ownership, timing, and failure model.

## Dedicated-Server Lens

When reading any engine subsystem, ask:

- Does it exist on a headless dedicated server?
- Who owns the authoritative state?
- At what lifecycle point is it created and destroyed?
- Does it run every tick, on demand, or asynchronously?
- What is replicated, predicted, derived, persisted, or purely cosmetic?
- What happens during travel, reconnect, packet loss, process crash, or version skew?
- Which metric proves it remains inside budget?

## See Also

- [GAMES Course Catalog](games-course-catalog.md)
- [GAMES Assignment Completion Tracker](assignment-completion-tracker.md)
- [GAMES101–102 Assignment Workbook](games101-102-assignment-workbook.md)
- [Engine, Animation, and Graphics-Pipeline Assignment Workbook](engine-animation-pipeline-assignment-workbook.md)
- [Advanced Simulation and Rendering Assignment Workbook](advanced-simulation-rendering-assignment-workbook.md)
- [GAMES104 Game-Engine Study Guide](games104-game-engine-study-guide.md)
- [Simulation and Animation Track](simulation-and-animation-track.md)
- [Toolchain and Rendering-Pipeline Track](toolchain-and-rendering-pipeline-track.md)
