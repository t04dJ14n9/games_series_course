# GAMES202 Real-Time Rendering Study Guide

> Sources: Lingqi Yan and GAMES, 2020
> Raw: [GAMES202 official course materials](../../raw/games-courses/games202-official-course-materials.md); [material recovery notes](../../raw/games-courses/2026-07-13-games-course-ingest-recovery-notes.md)
> Updated: 2026-07-13

## Overview

GAMES202 covers high-quality real-time rendering through shadows, environment lighting, global illumination, physically based shading, real-time ray tracing, reconstruction/denoising, and production techniques. For a game-backend engineer it is a systems-literacy course: learn what the client must produce each frame, why visible objects have unequal cost, and how world/network choices affect rendering. Deep shader implementation is optional unless moving toward client or engine rendering.

## Lecture Units

| Unit | Lectures | Main ideas | Backend relevance |
|---|---:|---|---|
| Pipeline review | 1–2 | Rendering pipeline, shaders, rendering equation, calculus review | Shared vocabulary and frame-budget awareness |
| Real-time shadows | 3–4 | Shadow maps, PCSS, VSSM, moments, SDF shadows | Light/object updates can trigger expensive visual work |
| Environment lighting | 5–6 | Prefiltering, split-sum, precomputed radiance transfer | Distinguish runtime state from baked/precomputed data |
| Global illumination | 7–9 | RSM, LPV, VXGI, SSAO, SSDO, SSR | Many effects are partial, view-dependent reconstructions |
| High-quality shading | 10–11 | Microfacets, GGX, multiple scattering, Disney BRDF, LTC, NPR | Material data is structured content with runtime cost |
| Real-time ray tracing | 12–13 | Motion vectors, temporal accumulation, filtering, SVGF-style denoising | History and temporal coherence matter; teleport/correction can invalidate history |
| Industrial techniques | 14 | AA, supersampling, cascaded/tiled/deferred shading, particles, engines | Broad performance and pipeline trade-offs |

## Recommended Depth

- Read lectures 1–2 and 14 carefully.
- Read 3–6 to understand precomputation versus dynamic state.
- Survey 7–13 and be able to state each method's input, approximation, history dependency, and failure mode.
- Implement shaders only if the current role requires rendering ownership.

## Server-Side Connections

Rendering is normally absent from a dedicated server, but rendering constraints still influence server decisions:

- Replication relevancy should correlate with gameplay importance, not merely visual distance.
- Teleports, corrections, spawning, and destruction can invalidate client temporal/render caches.
- LOD and world partitioning create client-visible discontinuities that networking must handle gracefully.
- Material/mesh/animation choices affect package size and client performance, while the server should avoid loading presentation-only assets.
- Debugging a “network” visual glitch may require separating authoritative state error from interpolation, animation, or temporal-rendering artifacts.

## Learning Exercise

For one networked actor, draw four timelines: authoritative server transforms, packets received by the client, interpolated/predicted client transforms, and rendered frames. Inject latency, one lost update, and a server correction. Explain which artifacts arise from networking and which arise from presentation/history.

## See Also

- [Toolchain and Rendering-Pipeline Track](toolchain-and-rendering-pipeline-track.md)
- [GAMES104 Game-Engine Study Guide](games104-game-engine-study-guide.md)
- [Backend to Game-Backend Learning Path](backend-to-game-engine-learning-path.md)
