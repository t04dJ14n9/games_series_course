# GAMES104 Game-Engine Study Guide

> Sources: GAMES104 instructors, 2022
> Raw: [GAMES104 official course materials](../../raw/games-courses/games104-official-course-materials.md)
> Updated: 2026-07-17

## Overview

GAMES104 is the central course for this transition. Its twenty-two archived lectures cover engine layers, world data, rendering, animation, physics, effects, tools, gameplay/AI, online architecture, data-oriented programming, job systems, Lumen, and Nanite. Read it as a study of boundaries—who owns data, when work runs, which layer may depend on which, and how content becomes runtime behavior—not as a catalog of features.

## Recommended Order

### Core architecture: Lectures 1–3

Learn the layered engine model, overall content/runtime pipeline, and game-world data organization. Your output should be a diagram with platform/core/resource/function/tool layers and the direction of dependencies.

### Gameplay and online: Lectures 15–20

These are the highest-value lectures for a game-backend engineer:

- 15: gameplay complexity and building blocks.
- 16–17: basic and advanced AI systems.
- 18–19: online-game architecture, authority, synchronization, and advanced networking topics.
- 20: data-oriented programming and job systems.

### Runtime support: Lectures 10–14

Study physics concepts/applications, effects, and toolchains. The key backend lesson is that runtime behavior depends on an offline content pipeline, reflection/metadata, serialization, validation, and packaging.

### Client systems: Lectures 4–9 and 21–22

Rendering, animation, Lumen, and Nanite are essential context but not the first specialization for a dedicated-server role. Learn inputs, outputs, data ownership, performance budgets, and server cut-lines.

## Architecture Illustration

```mermaid
flowchart TB
    Tools["Editor and toolchain"] --> Assets["Source assets + gameplay data"]
    Assets --> Cook["Import / validate / serialize / cook"]
    Cook --> Runtime["Runtime resource layer"]
    Platform["OS / CPU / GPU / network"] --> Core["Memory / tasks / reflection / serialization"]
    Core --> Runtime
    Runtime --> Systems["World / physics / animation / rendering / audio / navigation"]
    Systems --> Gameplay["Rules / abilities / AI / match flow"]
    Gameplay --> Online["Authority / RPC / replication / prediction"]
    Online --> Client["Client presentation"]
    Online --> Dedicated["Dedicated server simulation"]
```

The dedicated server keeps the platform/core/resource/world/gameplay/online path, while rendering and most presentation systems are absent or reduced. That is why a headless server is still an engine process rather than a conventional stateless API binary.

## Mapping into Unreal and Lyra

| GAMES104 concept | Unreal/Lyra place to inspect | Question |
|---|---|---|
| Layered architecture and modules | Engine modules, plugins, project modules | Which dependency direction keeps gameplay separate from engine/platform code? |
| World and object data | `UObject`, actors, components, worlds, subsystems | Who owns the object and what destroys it during travel? |
| Resource/content pipeline | Assets, reflection, serialization, Asset Manager, cooking | Is the data editor-only, cooked, replicated, or server-required? |
| Gameplay building blocks | Game Features, experience selection, Gameplay Ability System | How is a feature activated and how does state become authoritative? |
| Online architecture | Net driver, connections, RPCs, replicated properties, relevancy | Who may send it, who validates it, and who observes it? |
| Data-oriented/job systems | Task Graph and data-oriented subsystems | What work can run concurrently without violating world-state ownership? |

Use the linked UE 5.8 dedicated-server wiki route as the practical companion rather than trying to memorize engine APIs from slides alone. The runnable Unreal/Lyra workspace remains separate; this repository contains reviewed guidance and evidence contracts, not the project binaries, private configuration, or runtime proof.

## A Backend Engineer's Lecture Worksheet

For each lecture, fill in:

1. State: what data exists and in what representation?
2. Ownership: which subsystem creates, mutates, and destroys it?
3. Time: import time, load time, fixed tick, variable tick, async job, or network event?
4. Authority: client, server, shared deterministic computation, or presentation-only?
5. Budget: latency, bandwidth, memory, CPU tick, GPU frame, or content-build time?
6. Failure: bad asset, lost packet, late task, missing dependency, world travel, or version mismatch?
7. Evidence: which log, trace, profiler, replay, or test proves the behavior?

## Practical Milestones

### Milestone A: Lifecycle map

Trace process start → engine/game initialization → world creation → experience/game mode selection → player connection → pawn/ability readiness → match → travel/shutdown.

### Milestone B: One authoritative action

Choose one Lyra action. Record input, local prediction, network message, server validation, authoritative mutation, replication, and client correction.

### Milestone C: Headless cut-line

For each major subsystem, mark server-required, server-optional, client-only, or offline-tool-only. Validate assumptions by running the dedicated target and observing loaded modules/assets.

### Milestone D: Budget and failure test

Add a server metric for tick time and a gameplay counter. Test two clients, latency/packet loss, disconnect/reconnect, and clean shutdown. Record the failure behavior, not just the happy path.

## UE 5.8 Networking Companion

Use the UE 5.8 guides as a practical companion to the archived lectures and milestones. They do not replace the lecture models; they supply a first-party Unreal/Lyra route and explicit evidence gates for applying them.

| GAMES104 reading or milestone | UE 5.8 companion | What to extract |
|---|---|---|
| Lectures 18–19: online architecture, authority, synchronization, and prediction | [UE 5.8 Dedicated-Server Handbook](../unreal-engine/ue58-dedicated-server-handbook.md), then [Authority, Replication, RPCs, Ownership, and Movement](../unreal-engine/ue58-authority-replication-rpcs.md) | Separate the control plane from the gameplay data plane, then trace intent, validation, mutation, replicated observation, prediction, and correction. |
| Lectures 18–19: login, sessions, and connecting players to matches | [Sessions, EOS, Common User, and Lyra](../unreal-engine/ue58-sessions-eos-common-user-lyra.md) | Distinguish identity, session/lobby metadata, address resolution, UE connection, travel, experience activation, and external persistence. |
| Milestone A: lifecycle map | [UE 5.8 Dedicated-Server Handbook](../unreal-engine/ue58-dedicated-server-handbook.md) and [Deployment, Operations, Replays, and Security](../unreal-engine/ue58-deployment-operations-replays-security.md) | Extend process/world/player lifetime into allocation, readiness, drain, match completion, replay finalization, and classified exit. |
| Milestone B: one authoritative action | [Authority, Replication, RPCs, Ownership, and Movement](../unreal-engine/ue58-authority-replication-rpcs.md) and [Testing, Network Emulation, Debugging, and Profiling](../unreal-engine/ue58-network-testing-debugging-profiling.md) | Pair the action contract with server/client logs, controlled impairment, correction evidence, and a measured conclusion. |
| Milestone C: headless cut-line | [UE 5.8 Dedicated-Server Handbook](../unreal-engine/ue58-dedicated-server-handbook.md) and [Deployment, Operations, Replays, and Security](../unreal-engine/ue58-deployment-operations-replays-security.md) | Keep authoritative simulation in the headless process while assigning fleet, persistence, secrets, rollout, DDoS protection, and cross-region routing to explicit external owners. |
| Milestone D: budget and failure test | [Testing, Network Emulation, Debugging, and Profiling](../unreal-engine/ue58-network-testing-debugging-profiling.md) and [Deployment, Operations, Replays, and Security](../unreal-engine/ue58-deployment-operations-replays-security.md) | Record a reproducible process topology, impairment profile, profiler/trace capture, tick and replication evidence, recovery behavior, and operational shutdown proof. |

Complete the companion exercises in the same order as the [backend learning path's comprehensive UE route](backend-to-game-engine-learning-path.md#ue-58-dedicated-server-documentation-route). Keep editor, local macOS, packaged-target, and externally verified results labelled as different evidence lanes.

## Common Traps

- Treating the dedicated server as a stateless REST service.
- Performing persistence or blocking I/O in the hot tick.
- Assuming a replicated property is automatically secure or semantically valid.
- Mixing render/client asset requirements into server packages.
- Using averages while ignoring tick spikes and tail latency.
- Reading engine code without first identifying lifecycle, ownership, and thread.

## See Also

- [UE 5.8 Dedicated-Server Handbook](../unreal-engine/ue58-dedicated-server-handbook.md)
- [Backend to Game-Backend Learning Path](backend-to-game-engine-learning-path.md)
- [GAMES101 Foundations Study Guide](games101-foundations-study-guide.md)
- [Simulation and Animation Track](simulation-and-animation-track.md)
- [Toolchain and Rendering-Pipeline Track](toolchain-and-rendering-pipeline-track.md)
