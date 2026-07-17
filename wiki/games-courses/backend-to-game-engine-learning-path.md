# Backend to Game-Backend Learning Path

> Sources: GAMES001–GAMES401 course family, publication dates vary; Jason Gregory, Game Engine Architecture, 2026 Volume I: Foundations and Core Engine Systems (Zotero companion); Jason Gregory, Game Engine Architecture, 2026 Volume II: Graphics, Motion, and Sound (Zotero companion)
> Raw: [GAMES001](../../raw/games-courses/games001-official-course-materials.md); [GAMES002](../../raw/games-courses/games002-official-course-materials.md); [GAMES003](../../raw/games-courses/games003-official-course-materials.md); [GAMES101](../../raw/games-courses/games101-official-course-materials.md); [GAMES102](../../raw/games-courses/games102-official-course-materials.md); [GAMES103](../../raw/games-courses/games103-official-course-materials.md); [GAMES104](../../raw/games-courses/games104-official-course-materials.md); [GAMES105](../../raw/games-courses/games105-official-course-materials.md); [GAMES106](../../raw/games-courses/games106-official-course-materials.md); [GAMES201](../../raw/games-courses/games201-official-course-materials.md); [GAMES202](../../raw/games-courses/games202-official-course-materials.md); [GAMES203](../../raw/games-courses/games203-official-course-materials.md); [GAMES204](../../raw/games-courses/games204-official-course-materials.md); [GAMES301](../../raw/games-courses/games301-official-course-materials.md); [GAMES302](../../raw/games-courses/games302-official-course-materials.md); [GAMES401](../../raw/games-courses/games401-official-course-materials.md)
> Updated: 2026-07-17

## Overview

This route is for a traditional internet-backend engineer moving toward authoritative game servers. It does not study all sixteen GAMES courses in numerical order. Instead, it preserves the skills that already transfer—state modeling, distributed systems, failure handling, observability, security, and deployment—and adds the unfamiliar constraints: a continuously simulated world, hard tick budgets, engine-owned object lifetimes, prediction and reconciliation, spatial queries, physics authority, cooked content, and client performance.

The core is eighteen weeks at 9–12 hours per week. Every week ends in observable evidence: a runnable invariant, source trace, diagram, benchmark, profiler capture, or architecture decision. The 2026 two-volume *Game Engine Architecture* set is a companion in Zotero, not redistributed course material. Lyra exercises are performed in the separate local Unreal workspace; this public wiki records only source-level guidance and evidence contracts.

## How to Use the Route

Reserve three sessions each week:

1. Read the exact GAMES decks first and write three questions.
2. Read only the listed *Game Engine Architecture* sections, extracting state, ownership, timing, memory layout, failure modes, and trade-offs.
3. Complete the assignment lane, trace the matching Lyra flow, deliberately trigger one failure, and publish the exit artifact.

Use these evidence labels consistently:

- `[macOS-original]`: the original course or framework lane ran on this Mac.
- `[macOS-portable]`: deterministic semantics ran locally, while the original framework remains gated.
- `[macOS-MoltenVK/Metal]`: Vulkan source and validation ran through MoltenVK over Metal.
- `[macOS-run]`: the claimed Lyra behavior actually ran locally.
- `[external-legacy-x86_64]`: historical Piccolo/Xcode-era evidence remains pending.
- `[external-Unity]`: the exact Unity editor/runtime lane remains pending.
- `[external-Windows/DX12]`: the original Windows/DirectX 12 lane remains pending.
- `[external-NVIDIA-Vulkan]`: native NVIDIA Vulkan extension evidence remains pending.
- `[external-NVIDIA-CUDA]`: CUDA or PeriDyno evidence remains pending.
- `[source-only]`: a source trace is useful evidence, but it is not a runtime result.

The platform rule is simple: finish deterministic Mac evidence first, run the original lane where supported, and leave hardware-specific proof explicitly pending. Never convert a portable oracle or source trace into a claim that an unavailable runtime passed.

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
| Schema migration | Asset, serialization, and save versioning | Runtime objects and cooked assets must remain mutually compatible |
| APM and tracing | Frame profiler, network profiler, replay, and server metrics | Averages are insufficient because spikes violate the player experience |

## Eighteen-Week Core Route

### Week 1: Toolchain, targets, and reproducibility (M0)

**Time budget:** GAMES 2h; textbook 1.5h; assignment 3h; Lyra trace 3h; evidence 0.5h. Total: 10h

**Exact readings:** `GAMES002-Lecture01-Introduction.pdf`, `GAMES002-Lecture01-linux+shell.pptx`, `GAMES002-Lecture04-Git+GitHub.pptx`, `GAMES002-Lecture05-编译工具和包管理环境.pptx`, and selected workflow material from `GAMES002-Lecture06-代码编译器与笔记软件的使用技巧.pptx`; *Game Engine Architecture* Volume I §§1.5–1.6 and §§2.1–2.3.

**Assignment and Lyra exercise:** Complete GAMES002 HW1 file automation `[macOS-original]`. In Lyra, inventory the server, client, game, and editor targets; inspect the project descriptor and the primary module rules; distinguish source, generated code, compiled modules, cooked content, and packaged targets. Build only when the complete source/content environment is present, and otherwise label the trace `[source-only]`.

**Backend translation:** What are the game equivalents of a deployable artifact, dependency lock, schema migration, readiness probe, rollback, and reproducible production image?

**Exit artifact:** A version-pinned build/run/debug runbook plus a target matrix showing which modules and assets belong to editor, client, game, and dedicated-server outputs.

### Week 2: Coordinates as schemas

**Time budget:** GAMES 2.5h; textbook 2h; assignment 3h; Lyra trace 1.5h; evidence 1h. Total: 10h

**Exact readings:** `GAMES001-Lecture01.pptx` (Lectures 1–2), `GAMES001-Lecture04.pdf`, and `GAMES101_Lecture_02.pdf`; *Game Engine Architecture* Volume I §§5.2–5.5 and §5.7.

**Assignment and Lyra exercise:** Complete GAMES101 HW0 transformation warm-up `[macOS-original]`. In Lyra movement or targeting code, locate world/local transforms, units, axes, handedness assumptions, and timestamps without changing gameplay constants.

**Backend translation:** How would an API or type system prevent accidental mixing of coordinate frame, handedness, unit, scale, and timestamp as rigorously as a schema prevents mixing incompatible fields?

**Exit artifact:** A coordinate-contract sheet and one executable transform invariant that fails when frame order, units, or handedness are wrong.

### Week 3: Transform pipeline and first rasterization

**Time budget:** GAMES 3h; textbook 2h; assignment 3h; Lyra trace 2h; evidence 1h. Total: 11h

**Exact readings:** `GAMES101_Lecture_03.pdf`, `GAMES101_Lecture_04.pdf`, `GAMES101_Lecture_04_supp.pdf`, and `GAMES101_Lecture_05.pdf`; *Game Engine Architecture* Volume II §§11.3–11.4.

**Assignment and Lyra exercise:** Complete GAMES101 HW1 model/view/projection matrices `[macOS-original]`. Trace one gameplay position from authoritative world state and identify which camera, clip, and screen transforms are client-derived presentation.

**Backend translation:** Which representations are source-of-truth state, materialized views, cached projections, or presentation-only read models, and who is allowed to mutate each?

**Exit artifact:** A one-vertex world→view→clip→screen trace with matrix-order, perspective-divide, and viewport tests.

### Week 4: Depth, shading, and pipeline contracts

**Time budget:** GAMES 3h; textbook 2h; assignment 3h; Lyra trace 2h; evidence 1h. Total: 11h

**Exact readings:** `GAMES101_Lecture_06.pdf`, `GAMES101_Lecture_07.pdf`, `GAMES101_Lecture_08.pdf`, and `GAMES101_Lecture_09.pdf`; *Game Engine Architecture* Volume II §11.5 and §§12.4–12.5.

**Assignment and Lyra exercise:** Complete GAMES101 HW2 rasterization/z-buffer `[macOS-original]`; treat HW3 shader pipeline as stretch. Mark rendering, camera, HUD, VFX, and presentation modules as client-only or absent from the dedicated-server target.

**Backend translation:** What invariant prevents submission order from silently becoming conflict resolution, and how is a depth test like an explicit concurrency policy?

**Exit artifact:** A raster/depth/shading invariant report plus the first headless-server cut-line showing which presentation dependencies must not enter the server build.

### Week 5: Geometry and the asset/resource boundary

**Time budget:** GAMES 2.5h; textbook 2h; assignment 3h; Lyra trace 2h; evidence 1h. Total: 10.5h

**Exact readings:** `GAMES101_Lecture_10.pdf`, `GAMES101_Lecture_11.pdf`, `GAMES101_Lecture_12.pdf`, selected `GAMES102-13_TriangularMeshes.pdf`, and selected `GAMES102-19_Simplification.pdf`; *Game Engine Architecture* Volume I §§7.1–7.2 and Volume II §11.6.

**Assignment and Lyra exercise:** Complete GAMES002 HW3 mesh simplification `[macOS-original]`; optionally run GAMES102 HW9 QEM simplification `[macOS-portable]` because no recovered original target is claimed. Trace Asset Manager, cook, and runtime resource use in Lyra, classifying assets as server-required, client-only, or editor-only.

**Backend translation:** How do importing, validating, cooking, serialization, and asset-version compatibility resemble schema migration, and what invalidates a cooked artifact?

**Exit artifact:** A source-asset→import→validate→cook→package→load data-lineage DAG with content hash, version, compatibility, and rollback policy.

### Week 6: Ray queries, BVHs, and spatial consumers

**Time budget:** GAMES 2.5h; textbook 1.5h; assignments 4h; Lyra trace 2h; evidence 1h. Total: 11h

**Exact readings:** `GAMES101_Lecture_13.pdf` and `GAMES101_Lecture_14.pdf`; treat `GAMES101_Lecture_15.pdf` and `GAMES101_Lecture_16.pdf` as optional rendering depth; *Game Engine Architecture* Volume II §14.3.

**Assignment and Lyra exercise:** Complete GAMES101 HW5 intersections and HW6 BVH `[macOS-original]`. Trace ranged-weapon target gathering and hit confirmation in Lyra, separating a local query or prediction from server validation and authoritative damage.

**Backend translation:** Who owns a spatial index, what mutations invalidate it, how is it rebuilt, and which false positives or false negatives are acceptable for relevancy, collision, or hit validation?

**Exit artifact:** A BVH-versus-brute-force benchmark plus an authoritative hit-query sequence diagram with ownership, tolerance, and invalidation points.

### Week 7: Fixed-step simulation and the game loop (M1)

**Time budget:** GAMES 2.5h; textbook 2h; assignment 3h; Lyra trace 2h; evidence 1h. Total: 10.5h

**Exact readings:** `GAMES101_Lecture_21.pdf` and `GAMES101_Lecture_22.pdf`; *Game Engine Architecture* Volume I §§8.1–8.6.

**Assignment and Lyra exercise:** Complete GAMES101 HW8 mass-spring rope `[macOS-original]`. Identify game, physics, animation, and network timelines in Lyra; inspect server FPS/tick reporting without changing engine scheduling.

**Backend translation:** Why is a tick not a cron job or request callback, what work must never block the hot loop, and where should slow persistence or telemetry leave the simulation thread?

**Exit artifact:** A fixed-step stability report across timestep choices and a preliminary server tick budget with p50, p95, p99, maximum, and blocking-work rules.

### Week 8: Engine layers, worlds, and startup

**Time budget:** GAMES 3h; textbook 2h; assignment 2.5h; Lyra trace 2.5h; evidence 1h. Total: 11h

**Exact readings:** `GAMES104_Lecture01.pdf`, `GAMES104_Lecture02.pdf`, and `GAMES104_Lecture03.pdf`; *Game Engine Architecture* Volume I §1.5 and §6.1, and Volume II §§16.1–16.3.

**Assignment and Lyra exercise:** Complete GAMES104 PA01 Build and Run Pilot Engine `[macOS-portable][external-legacy-x86_64]`. Trace process → GameInstance → World → GameMode/GameState → Experience loading → waiting-player spawn, then note travel and shutdown edges.

**Backend translation:** How do process-, world-, connection-, player-, and pawn-scoped objects differ from singleton, service, request, transaction, and session scopes?

**Exit artifact:** A startup, experience activation, player admission, travel, and shutdown sequence diagram annotated with creation owner and teardown responsibility.

### Week 9: Toolchains and data-driven composition (M2)

**Time budget:** GAMES 2h; textbook 2h; assignment 3h; Lyra trace 2h; evidence 1h. Total: 10h

**Exact readings:** `GAMES104_Lecture13.pdf` and `GAMES104_Lecture14.pdf`; *Game Engine Architecture* Volume I §6.5 and §§7.1–7.2, and Volume II §16.4.

**Assignment and Lyra exercise:** Complete GAMES104 PA04 Tool Chains `[macOS-portable][external-legacy-x86_64]`. Trace Experience data asset → Asset Manager → Game Feature activation → actions in Lyra, recording which transitions require metadata, code, configuration, or cooked bytes.

**Backend translation:** Where are compatibility checks, rollout boundaries, and rollback points when native code, reflection metadata, assets, and gameplay data change together?

**Exit artifact:** A content-build and feature-activation pipeline plus a runtime data-contract table covering version, owner, validator, load phase, failure behavior, and deployment unit.

### Week 10: Gameplay objects, AI, and ownership

**Time budget:** GAMES 2.5h; textbook 2h; assignment 3h; Lyra trace 2h; evidence 1h. Total: 10.5h

**Exact readings:** `GAMES104_Lecture15.pdf`, `GAMES104_Lecture16.pdf`, and `GAMES104_Lecture17.pdf`; *Game Engine Architecture* Volume II §§17.1–17.2, §17.5, §17.8, and §17.10.

**Assignment and Lyra exercise:** Complete the GAMES101 final authoritative server-state visualizer `[macOS-original]`. Trace connection → PlayerController/PlayerState → Pawn initialization → gameplay-ready → death → respawn in Lyra.

**Backend translation:** When should state live on an actor, component, PlayerState, world subsystem, match service, or external durable service, and what lifetime or authority error follows from choosing the wrong owner?

**Exit artifact:** A gameplay ownership/lifetime map and a component contract for one ability, including inputs, authoritative state, derived state, replication, failure, and teardown.

### Week 11: Authority, prediction, and replication

**Time budget:** GAMES 2.5h; textbook 1.5h; synthesis assignment 3h; Lyra trace 2.5h; evidence 1h. Total: 10.5h

**Exact readings:** `GAMES104_Lecture18.pdf` and `GAMES104_Lecture19.pdf`; review *Game Engine Architecture* Volume I §§8.4–8.5 and Volume II §17.5, §17.8, and §17.10. Treat the textbook as engine context, not as a networking-transport textbook.

**Assignment and Lyra exercise:** Write the curriculum synthesis assignment “Network Contract ADR.” Trace one ranged action through local prediction, target data or RPC, server validation, authoritative mutation, replication, correction, and presentation. Use loopback/private sessions only; `[source-only]` is acceptable for the trace, but runtime claims require `[macOS-run]`.

**Backend translation:** How do retry and idempotency change when commands are ordered, predicted, duplicated, rejected, reconciled, or replayed under packet loss?

**Exit artifact:** An action sequence diagram and field table for owner, direction, reliability, ordering, relevancy, validation, reconciliation, persistence, and abuse controls.

### Week 12: Data-oriented design and jobs (M3)

**Time budget:** GAMES 2h; textbook 3h; assignment 3h; Lyra trace 2h; evidence 1h. Total: 11h

**Exact readings:** `GAMES104_Lecture20.pdf`, `lec1-physics.pdf`, and `lec1-taichi.pdf`; *Game Engine Architecture* Volume I §3.3, §4.3, §§4.5–4.8, skim §§4.9–4.10, and Volume II §17.7.

**Assignment and Lyra exercise:** Complete GAMES201 HW0 Taichi warm-up `[macOS-original: Metal]`. Draw a dependency DAG for one Lyra gameplay update and mark game-thread-only Actor/UObject mutation versus safe asynchronous computation; do not move Actor/UObject mutation off-thread.

**Backend translation:** What does a task graph add beyond a worker pool, and how do cache locality, dependency ownership, work granularity, and synchronization alter throughput reasoning?

**Exit artifact:** A job DAG, race analysis, ownership rules, and one deliberately failing ordering or data-race test in a safe portable fixture.

### Week 13: Rigid bodies and server authority

**Time budget:** GAMES 3h; textbook 2h; assignment 3h; Lyra trace 2h; evidence 1h. Total: 11h

**Exact readings:** `GAMES103-01-intro.pptx`, `GAMES103-03-rigid.pptx`, and `GAMES103-04-rigidcontact.pptx`; use `GAMES103-02-math.pptx` only for math recovery; *Game Engine Architecture* Volume II §§14.1–14.2 and §§14.4–14.5.

**Assignment and Lyra exercise:** Complete GAMES103 Lab 1 Angry Bunny `[macOS-portable][external-Unity]`. Trace CharacterMovement or other physics state and its replication boundaries in Lyra without claiming cross-platform numerical determinism.

**Backend translation:** When is replaying input sufficient, and when must the server replicate or snapshot state because numerical reproduction across machines, timesteps, or versions is unsafe?

**Exit artifact:** An integrator/contact report and an authoritative-versus-derived physics-state list with correction, snapshot, tolerance, and rollback rules.

### Week 14: Collision and hit-validation policy

**Time budget:** GAMES 2h; textbook 2h; assignment 3.5h; Lyra trace 2h; evidence 1h. Total: 10.5h

**Exact readings:** `GAMES103-09-collision.pptx`, supported by `GAMES103-06-constraints.pptx`; *Game Engine Architecture* Volume II §14.3 and §§14.5–14.6.

**Assignment and Lyra exercise:** Complete GAMES104 PA03 Animation and Physics `[macOS-portable][external-legacy-x86_64]`. Classify Lyra weapon traces, character collision, ragdolls, particles, and effects as authoritative, validated, replicated-derived, predicted, or cosmetic.

**Backend translation:** What tolerance, rewind window, ownership check, sequencing rule, and anti-replay rule should guard a client-reported hit?

**Exit artifact:** A collision-authority matrix and one deliberately failing hit-validation test that demonstrates rejection of stale, impossible, duplicate, or unauthenticated intent.

### Week 15: Animation state and character lifetime (M4)

**Time budget:** GAMES 3h; textbook 2h; assignment 3h; Lyra trace 2h; evidence 1h. Total: 11h

**Exact readings:** `GAMES104_Lecture08.pdf`, `GAMES104_Lecture09.pdf`, `01---Introduction.pdf`, `03---Forward-and-Backward-Kinematics.pdf`, `05---Data-driven-Animation.pdf`, and selected `07---Skinning.pdf`; *Game Engine Architecture* Volume II §§13.2–13.6 and §§13.9–13.10, with §§13.11–13.12 as a skim.

**Assignment and Lyra exercise:** Complete GAMES105 Lab 1 forward/inverse kinematics `[macOS-original]`. Trace an Ability System Component owned by PlayerState with a replaceable Pawn avatar across spawn, death, and respawn.

**Backend translation:** Which state belongs to the account, match player, current life/avatar, animation presentation, or client prediction buffer, and which survives reconnect or respawn?

**Exit artifact:** A character-state lifetime/replication table plus an animation-state diagram that distinguishes gameplay authority from presentation.

### Week 16: Vulkan concepts, Metal execution

**Time budget:** GAMES 3h; textbook 1.5h; assignment 4h; Lyra trace 1.5h; evidence 1h. Total: 11h

**Exact readings:** `GAMES106-01.pdf`, `GAMES106-02.pdf`, `GAMES106-03.pdf`, and `GAMES106-04.pdf`; *Game Engine Architecture* Volume I §4.11 and Volume II §11.4.

**Assignment and Lyra exercise:** Complete GAMES106 HW0 Vulkan triangle `[macOS-MoltenVK/Metal]`; treat HW1 GLTF animation/PBR as stretch. Compare Lyra server/client targets and module dependencies, proving the headless cut-line without introducing renderer dependencies. GAMES106 HW2 remains `[external-NVIDIA-Vulkan]`.

**Backend translation:** What does a validation-clean MoltenVK run prove, what remains Vulkan- or driver-specific, and why should a dedicated server avoid the graphics dependency entirely?

**Exit artifact:** A validation-clean capture, a Vulkan→MoltenVK→Metal concept map, and a server-rendering dependency cut-line with explicit pending native-NVIDIA evidence.

### Week 17: Profiling, LOD, and client cost (M5)

**Time budget:** GAMES 3.5h; textbook 1.5h; assignment 3.5h; Lyra trace 2h; evidence 1h. Total: 11.5h

**Exact readings:** required `GAMES106-06.pdf`, `GAMES106-07.pdf`, `GAMES106-10.pdf`, `GAMES106-11.pdf`, and `GAMES106-12.pdf`; skim `GAMES106-08.pdf` and `GAMES106-09.pdf`; add `GAMES202_Lecture_01.pdf`, `GAMES202_Lecture_02.pdf`, and `GAMES202_Lecture_14.pdf`; *Game Engine Architecture* Volume I §2.3 and §10.8, and Volume II §§11.5–11.6.

**Assignment and Lyra exercise:** Complete GAMES106 HW3 attribute-aware QEM `[macOS-original]`; optionally complete GAMES202 HW0 Blinn–Phong `[macOS-original: WebGL/Metal]`. Define Lyra actor relevancy and update priorities from gameplay importance, distance, visibility, rendering cost, and bandwidth; capture tick/network profiler evidence when runnable.

**Backend translation:** How do tick spikes, replication bytes, actor counts, relevancy, and client render cost replace average request throughput as capacity-planning signals?

**Exit artifact:** A budget sheet with tick p50/p95/p99/max, bytes per connection, replicated actor count, prioritization thresholds, and an LOD/relevancy policy.

## UE 5.8 Dedicated-Server Documentation Route

Use this first-party companion route before attempting the Week 18 vertical slice. It turns the curriculum's engine and networking concepts into one ordered UE 5.8 study sequence while keeping source reading, local evidence, and external platform verification distinct:

1. Start with the [UE 5.8 Dedicated-Server Handbook](../unreal-engine/ue58-dedicated-server-handbook.md) to establish the continuously simulated authority model, process boundaries, Lyra path, and server-plus-two-clients evidence contract.
2. Read [Build, Cook, Package, and Run](../unreal-engine/ue58-build-cook-package-run.md) to separate target products, cooked content, staging, launch configuration, and truthful platform labels.
3. Work through [Authority, Replication, RPCs, Ownership, and Movement](../unreal-engine/ue58-authority-replication-rpcs.md) and trace one predicted client action through server validation, authoritative mutation, replication, and correction.
4. Add the control plane with [Sessions, EOS, Common User, and Lyra](../unreal-engine/ue58-sessions-eos-common-user-lyra.md), keeping identity, session metadata, address resolution, the UE gameplay connection, and external persistence as separate boundaries.
5. Build a reproducible evidence lane with [Testing, Network Emulation, Debugging, and Profiling](../unreal-engine/ue58-network-testing-debugging-profiling.md) before drawing performance or correctness conclusions.
6. Only after the generic replication path is understood, compare [Iris and Replication Graph](../unreal-engine/ue58-iris-and-replication-graph.md). Iris remains Experimental and opt-in in UE 5.8, and Iris and Replication Graph are alternative paths that cannot drive the same network driver.
7. Finish with [Deployment, Operations, Replays, and Security](../unreal-engine/ue58-deployment-operations-replays-security.md) to place the engine process inside the wider fleet, observability, persistence, rollout, and incident-response system.

For each guide, complete its verification exercise and carry the resulting evidence into the matching weekly note. A source trace or portable Mac lane remains useful intermediate evidence, but it does not fill an unexecuted packaged-server or external-platform gate.

### Week 18: Authoritative vertical slice (M6)

**Time budget:** review 1.5h; integration 8h; failure/performance tests 1.5h; documentation 1h. Total: 12h

**Exact readings:** revisit `GAMES104_Lecture18.pdf`, `GAMES104_Lecture19.pdf`, and `GAMES104_Lecture20.pdf`; use `week_4.pdf` from GAMES003 for experiment design; *Game Engine Architecture* Volume I §§10.1 and 10.8 and Volume II §17.10.

**Assignment and Lyra exercise:** Complete M6 “Authoritative Lyra Vertical Slice”: run one dedicated server and two local clients; execute one predicted action with server validation and correction; test latency/loss, invalid or duplicate intent, disconnect/reconnect, and controlled shutdown. Use loopback/private infrastructure and disposable test state.

**Backend translation:** Which concerns remain inside the match process, and which belong to identity, matchmaking, fleet allocation, persistence, economy, telemetry, moderation, or anti-cheat services?

**Exit artifact:** A complete capstone evidence pack: reproducible commands and versions, runtime captures, structured metrics, failure results, sequence diagram, architecture note, hashes, known limitations, and an explicit score against the rubric below. `[source-only]` cannot pass M6.

## Milestone Acceptance Gates

Milestones are stop/go reviews. Do not advance merely because the calendar moved.

### M0 — Reproducible environment acceptance gate

End of Week 1. Pass when the runbook pins engine/project revisions and tool versions, identifies every build target, separates source/generated/modules/cooked/package artifacts, and either records a successful local build/run or labels the source-only limitation precisely.

### M1 — Real-time foundations acceptance gate

End of Week 7. Pass when transform, raster/depth, asset, spatial-query, and fixed-step artifacts exist; at least one deterministic failure was reproduced; and the first headless cut-line plus tick budget are defensible.

### M2 — Engine lifecycle and content acceptance gate

End of Week 9. Pass when startup/travel/shutdown and Experience/Game Feature activation are diagrammed with owners, lifetimes, cooked-data dependencies, compatibility checks, and rollback boundaries.

### M3 — Gameplay authority, networking, and jobs acceptance gate

End of Week 12. Pass when one gameplay action has a complete ownership/authority/prediction/replication contract and its job DAG keeps Actor/UObject mutation on the correct thread. Source traces are acceptable for intermediate learning, but runtime claims require runtime evidence.

### M4 — Physics and character authority acceptance gate

End of Week 15. Pass when the collision-authority matrix, deliberate rejection test, physics state policy, and account→player→pawn→animation lifetime model agree about ownership, rewind, correction, respawn, and reconnect.

### M5 — Graphics platform and performance literacy acceptance gate

End of Week 17. Pass when a validation-clean MoltenVK/Metal result, server-renderer cut-line, and measured tick/network/client-cost budget exist, with native NVIDIA Vulkan evidence still clearly pending where required.

### M6 — Authoritative Lyra vertical-slice acceptance gate

End of Week 18. Pass at 80/100 or better on the rubric, with all mandatory runtime gates: one real dedicated server, two clients, one predicted action accepted or corrected by server authority, latency/loss evidence, invalid or duplicate command handling, reconnect behavior, controlled shutdown, and server metrics.

## Weekly Evidence Note Template

Create one evidence note per week using this structure:

```markdown
# Week NN — topic

- Dates and actual hours:
- GAMES files completed:
- GEA volume/sections completed:
- Assignment and platform label:
- Tool/engine/project versions:
- Reproduction commands:
- Predicted invariant:
- Deliberately triggered failure:
- Observed result and machine-readable evidence:
- Lyra type/flow traced:
- Authoritative / replicated / predicted / derived / cosmetic state:
- Exit artifact path and SHA-256:
- Backend translation:
- Pending external-platform evidence:
- Milestone decision: pass / recover / blocked
```

An image by itself is weak evidence. Preserve the command, version, deterministic invariant, result, output path or hash, and one intentionally triggered failure. Limit textbook notes to five useful annotations per section: definition, invariant, architectural boundary, failure mode, and Lyra mapping.

## Zotero Navigation

Open:

`Graphics & Games → GAMES Series Curriculum → 00 - Study Plan and Index`

Then open the relevant sibling course collection, `GAMES001` through `GAMES401`, and search the exact filename listed for that week. Sort by title for a numbered sequence.

Rules:

- Use Zotero for PDFs, PPTX, DOCX readings, and assignment specifications; executable assignment code remains in the repository.
- Locate the books by exact title and year: 2026 Volume I, *Foundations and Core Engine Systems*, and 2026 Volume II, *Graphics, Motion, and Sound*.
- The books are companion references. Do not duplicate them into course collections or add their bytes to this repository.
- Prefer exact filename plus the course tag over fuzzy title search.
- A reused attachment may have a slightly different display title. Confirm its course and SHA identity instead of creating a duplicate.
- Record completion in the weekly evidence note, not by renaming or editing Zotero attachments.
- If a document is absent, consult the corresponding immutable course manifest from the Raw metadata, mark the reading pending, and do not silently substitute another lecture.

## Assignment Consumption Loop

Use lectures to form a model, then use assignments to falsify it:

1. Pick the matching row in the [Assignment Completion Tracker](assignment-completion-tracker.md) and read its platform/data boundary.
2. Open the relevant workbook: [GAMES101–102](games101-102-assignment-workbook.md), [engine/animation/graphics pipeline](engine-animation-pipeline-assignment-workbook.md), or [advanced simulation/rendering](advanced-simulation-rendering-assignment-workbook.md).
3. Predict one invariant and one failure mode before running anything.
4. Run the portable deterministic command first and inspect machine-readable evidence rather than accepting a picture alone.
5. Run the original framework where the declared environment supports it. Keep Windows/DX12, legacy x86_64/Xcode, NVIDIA Vulkan, CUDA, exact Unity, Qt 5, and gated-dataset claims pending until their own evidence exists.
6. Write the backend translation: authority, derived state, tick/frame/job boundary, lifetime, retry/replay behavior, failure recovery, and production metric.

## Reading Protocol

For every week:

1. Preview headings and write three questions.
2. Read the decks before watching video; use video to repair a specific gap.
3. Read the exact textbook sections after the decks, looking only for state, ownership, timing, memory layout, failure, and trade-offs.
4. Map the concept to one Lyra type or flow.
5. Run the assignment and preserve command, version, invariant, output path/hash, and one deliberate failure.
6. Finish the exit artifact. Passive reading does not complete a week.

## Dedicated-Server Lens

When reading any subsystem, ask:

- Does it exist on a headless dedicated server?
- Who owns the authoritative state?
- At what lifecycle point is it created and destroyed?
- Does it run every tick, on demand, or asynchronously?
- What is replicated, predicted, reconciled, derived, persisted, or purely cosmetic?
- What happens during travel, reconnect, packet loss, duplicate input, process crash, or version skew?
- Which metric proves it remains inside budget?

## Missed-Week Recovery

Use this priority order:

- **P0:** portable test, Lyra trace, and exit artifact.
- **P1:** required decks and exact textbook sections.
- **P2:** videos, stretch assignments, and external-platform originals.

If a week falls below seven hours, complete the minimum lane: one indispensable deck, the key textbook section, portable assignment evidence, one Lyra source trace, and a one-page artifact. Recover the remainder during the next week.

If two weeks remain incomplete, stop at the next milestone and insert a recovery week. Extend the calendar instead of doubling the next workload. Do not advance past M3 or M6 with missing authority/network evidence.

Windows, NVIDIA, CUDA, exact-Unity, Qt, and legacy-Xcode gates do not block the Mac curriculum after portable evidence passes. Batch them later on matching hardware and retain their pending labels. A source-only Lyra trace is useful but never substitutes for the M6 runtime gate.

## Follow-on Specialization Semesters

Choose one specialization at a time after M6.

1. **Networked gameplay/backend — 12 weeks.** Revisit GAMES104 Lectures 15–20; study *Game Engine Architecture* Volume II Chapters 16–18; trace Lyra connection, Experience, Gameplay Ability System, replication, and session flows; and use GAMES003 experiment-design material. Capstone: a match-allocator mock and authoritative match-result pipeline with idempotent persistence.
2. **Physics and simulation — 14 weeks.** Complete GAMES103, GAMES201, and GAMES401 with GAMES001 differential-equation and optimization refreshers. Run Taichi and portable Mac lanes first; preserve GAMES401 CUDA/PeriDyno claims as `[external-NVIDIA-CUDA]`.
3. **Character systems — 12 weeks.** Complete GAMES105, revisit GAMES104 Lectures 8–9 and 15–17, and pair them with *Game Engine Architecture* Volume II Chapter 13. Capstone: a respawn-safe authoritative character stack separating PlayerState, Pawn/avatar, abilities, movement, and animation presentation.
4. **Rendering and GPU platform — 14 weeks.** Finish the remaining GAMES101 rendering lectures, all GAMES106 and GAMES202, and *Game Engine Architecture* Volume II Chapters 11–12. Use Vulkan concepts and source with MoltenVK/Metal locally; run hardware-specific NVIDIA Vulkan work later.
5. **Geometry and world/asset tooling — 14–16 weeks.** Complete GAMES102, GAMES203 Lectures 1–12, GAMES301 Lectures 1–15, and GAMES302 Lectures 1–12, supported by *Game Engine Architecture* Volume I Chapters 6–7. Run deterministic Mac implementations first; Utopia originals remain `[external-Windows/DX12]`, and the recovered GAMES301 UI keeps its Qt 5 gate.
6. **Computational imaging — 12–14 weeks.** Complete all 24 GAMES204 lectures and its guest lecture, selected GAMES001 Fourier/probability/linear-systems material, and GAMES203 scanning/MVS. Build a reproducible imaging pipeline with explicit calibration, dataset, metric, and uncertainty contracts.
7. **Research discipline — 10–12 weeks.** Complete GAMES003 Weeks 1–11 and apply its experiment-design, literature, ablation, and reporting methods to one result from another specialization. Where a course has no public prompt, run a clearly labeled reproduction study rather than inventing “official” homework.

Together these semesters consume every one of the sixteen course manifests while keeping the core route focused on the backend-to-authoritative-server transition.

## M6 Capstone Rubric

| Area | Points | Full-credit evidence |
|---|---:|---|
| Reproducible server build/run | 10 | Exact engine/project revisions, tool versions, commands, server target, clean startup, and controlled shutdown |
| Lifecycle and boundaries | 15 | Correct GameInstance, World, GameMode, GameState, PlayerState, and Pawn lifetimes; external-service boundary documented |
| Authority and gameplay correctness | 20 | Server owns mutation, rejects invalid client intent, and distinguishes persistent, replicated, predicted, derived, and cosmetic state |
| Replication and prediction | 20 | Two clients, one predicted action, correction path, ownership/relevancy reasoning, and measured network evidence |
| Failure and security behavior | 15 | Latency/loss, duplicate/invalid command, disconnect/reconnect, and controlled persistence/outcome behavior |
| Performance and observability | 15 | Tick p50/p95/p99/max, replication counters, structured logs/traces, budget, and alert thresholds |
| Documentation and evidence | 5 | Architecture note, sequence diagram, commands, hashes/captures, known limitations, and no redistributed proprietary content |

Pass at 80/100, but scoring cannot waive the mandatory gates: a real dedicated server, two clients, one authoritative predicted action, latency/loss evidence, reconnect behavior, controlled shutdown, and server metrics.

## See Also

- [GAMES Course Catalog](games-course-catalog.md)
- [GAMES Assignment Completion Tracker](assignment-completion-tracker.md)
- [GAMES101–102 Assignment Workbook](games101-102-assignment-workbook.md)
- [Engine, Animation, and Graphics-Pipeline Assignment Workbook](engine-animation-pipeline-assignment-workbook.md)
- [Advanced Simulation and Rendering Assignment Workbook](advanced-simulation-rendering-assignment-workbook.md)
- [GAMES101 Foundations Study Guide](games101-foundations-study-guide.md)
- [GAMES104 Game-Engine Study Guide](games104-game-engine-study-guide.md)
- [GAMES202 Real-Time Rendering Study Guide](games202-realtime-rendering-study-guide.md)
- [Simulation and Animation Track](simulation-and-animation-track.md)
- [Geometry, Imaging, and Numerical Track](geometry-imaging-and-numerical-track.md)
- [Toolchain and Rendering-Pipeline Track](toolchain-and-rendering-pipeline-track.md)
