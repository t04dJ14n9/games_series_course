# GAMES Course Series: Catalog and Archive Map

> Sources: GAMES, Unknown; course instructors, Unknown
> Raw: [GAMES001](../../raw/games-courses/games001-official-course-materials.md); [GAMES002](../../raw/games-courses/games002-official-course-materials.md); [GAMES003](../../raw/games-courses/games003-official-course-materials.md); [GAMES101](../../raw/games-courses/games101-official-course-materials.md); [GAMES102](../../raw/games-courses/games102-official-course-materials.md); [GAMES103](../../raw/games-courses/games103-official-course-materials.md); [GAMES104](../../raw/games-courses/games104-official-course-materials.md); [GAMES105](../../raw/games-courses/games105-official-course-materials.md); [GAMES106](../../raw/games-courses/games106-official-course-materials.md); [GAMES201](../../raw/games-courses/games201-official-course-materials.md); [GAMES202](../../raw/games-courses/games202-official-course-materials.md); [GAMES203](../../raw/games-courses/games203-official-course-materials.md); [GAMES204](../../raw/games-courses/games204-official-course-materials.md); [GAMES301](../../raw/games-courses/games301-official-course-materials.md); [GAMES302](../../raw/games-courses/games302-official-course-materials.md); [GAMES401](../../raw/games-courses/games401-official-course-materials.md); [initial recovery notes](../../raw/games-courses/2026-07-13-games-course-ingest-recovery-notes.md); [lecture-gap recovery](../../raw/games-courses/2026-07-15-games-lecture-gap-recovery.md)
> Updated: 2026-07-16

## Overview

The catalog covers the full sixteen-course family visible in the official GAMES navigation: three prerequisite courses (001–003), six introductory/core courses (101–106), four 200-level specializations (201–204), two 300-level geometry/numerics courses (301–302), and GAMES401. The private working archive verified every lecture-note file published through an official public course resource, including the formerly unlinked GAMES001 topology deck and all 24 GAMES204 lectures plus its guest lecture. The public repository carries manifests, hashes, and reacquisition metadata rather than those downloaded bytes. Video streams remain indexed as links rather than mirrored.

## Lecture-Note Completeness

- GAMES001 lectures 1–16 were verified in the private archive. Lectures 1/2 share one deck and lectures 8/9 share one deck; lecture 16 was recovered from the official object store.
- GAMES204 lectures 1–24 and the guest lecture were validated as 25 PDFs from the official public folder.
- The other fourteen courses matched their official published deck listings in the private archive. Public-clone users should reacquire the bytes through the recorded sources.
- This statement covers lecture notes. Assignment specifications, solutions, and executable verification are tracked separately: all 58 public artifacts now have passing portable lanes, with original-framework and external platform/data boundaries recorded without conflating them.

## How the Archive Is Organized

Each course has one immutable raw manifest. Open that manifest to see the cleaned official syllabus, local file links, upstream provenance, Bilibili links, homework systems, and associated repositories. The wiki pages synthesize a reading order; the raw manifests remain the source of truth.

The official platform describes thirteen main courses while its current navigation also exposes GAMES001–003. This wiki treats 001–003 as the prerequisite tier and the other thirteen as the main series.

## Assignment Consumption Layer

Use the [Assignment Completion Tracker](assignment-completion-tracker.md) as the source of truth for the 58 public artifacts, learner checkboxes, commands, evidence states, and macOS/external gates. It divides into three role-oriented workbooks:

1. [GAMES101–102 Assignment Workbook](games101-102-assignment-workbook.md) — tooling, transforms, rasterization, spatial queries, simulation basics, geometry, and asset processing.
2. [Engine, Animation, and Graphics-Pipeline Assignment Workbook](engine-animation-pipeline-assignment-workbook.md) — GAMES103–106 with authority, lifecycle, character state, Vulkan/MoltenVK, and platform boundaries.
3. [Advanced Simulation and Rendering Assignment Workbook](advanced-simulation-rendering-assignment-workbook.md) — GAMES201/202/301/401 with numerical, GPU, dataset, and CUDA evidence contracts.

The workbooks are a reading and practice order, not a replacement for the immutable raw manifests or the machine-readable assignment manifest.

## Course Map

| Course | Focus | Best use for a backend-to-game transition | Local source |
|---|---|---|---|
| GAMES001 | Mathematics for graphics | Refresh transformations, probability, Fourier ideas, differential equations, and optimization only as needed | [Manifest](../../raw/games-courses/games001-official-course-materials.md) |
| GAMES002 | Graphics development tools | Immediate value: shell, Git, compilers, package/build environments, editors, and 3D tools | [Manifest](../../raw/games-courses/games002-official-course-materials.md) |
| GAMES003 | Research literacy | Reading papers, establishing evidence, experiments, writing, and research workflow | [Manifest](../../raw/games-courses/games003-official-course-materials.md) |
| GAMES101 | Modern computer graphics | Core vocabulary for transforms, rasterization, geometry, ray tracing, cameras, animation, and simulation | [Manifest](../../raw/games-courses/games101-official-course-materials.md) |
| GAMES102 | Geometry modeling and processing | Mesh data structures, processing, parameterization, reconstruction, and geometry homework | [Manifest](../../raw/games-courses/games102-official-course-materials.md) |
| GAMES103 | Physics-based animation | Rigid bodies, contact, cloth, constraints, FEM, collision, waves, and fluids | [Manifest](../../raw/games-courses/games103-official-course-materials.md) |
| GAMES104 | Modern game engines | Primary course: architecture, world data, rendering, animation, physics, gameplay, tools, online architecture, and job systems | [Manifest](../../raw/games-courses/games104-official-course-materials.md) |
| GAMES105 | Character animation | Kinematics, animation, skinning, articulated bodies, control, trajectory optimization, and reinforcement learning | [Manifest](../../raw/games-courses/games105-official-course-materials.md) |
| GAMES106 | Modern graphics pipeline | Vulkan-oriented rendering pipeline principles, optimization, geometry/texture processing, and shader work | [Manifest](../../raw/games-courses/games106-official-course-materials.md) |
| GAMES201 | Advanced physics engines | Hands-on Taichi simulation: Lagrangian/Eulerian methods, FEM, fluids, MPM, and solvers | [Manifest](../../raw/games-courses/games201-official-course-materials.md) |
| GAMES202 | High-quality real-time rendering | Shadows, environment lighting, GI, PBR, real-time ray tracing, denoising, and industrial rendering techniques | [Manifest](../../raw/games-courses/games202-official-course-materials.md) |
| GAMES203 | 3D reconstruction and understanding | Scanning, registration, surface reconstruction, SfM/MVS, point clouds, meshes, and geometric deep learning | [Manifest](../../raw/games-courses/games203-official-course-materials.md) |
| GAMES204 | Computational imaging | Forward/inverse imaging, optics, sensors, reconstruction, and computational camera systems | [Manifest](../../raw/games-courses/games204-official-course-materials.md) |
| GAMES301 | Surface parameterization | Discrete parameterization, distortion control, conformal maps, meshing, and practical frameworks | [Manifest](../../raw/games-courses/games301-official-course-materials.md) |
| GAMES302 | Isogeometric analysis | Geometry representation joined to numerical simulation, domain parameterization, FEM variants, and optimization | [Manifest](../../raw/games-courses/games302-official-course-materials.md) |
| GAMES401 | PeriDyno physics simulation | GPU/CUDA physics-engine architecture, rigid bodies, SPH, peridynamics, Vulkan compute, and CAE/FEM | [Manifest](../../raw/games-courses/games401-official-course-materials.md) |

## Dependency View

```mermaid
flowchart TD
    A["GAMES001: Math"] --> D["GAMES101: Graphics foundation"]
    B["GAMES002: Tools"] --> D
    C["GAMES003: Research literacy"] --> R["Paper-driven specializations"]
    D --> E["GAMES104: Game engine architecture"]
    D --> F["GAMES102: Geometry"]
    D --> G["GAMES103 / 105: Simulation and animation"]
    D --> H["GAMES106 / 202: Real-time rendering"]
    F --> I["GAMES203 / 301 / 302"]
    G --> J["GAMES201 / 401"]
    H --> K["Client rendering specialization"]
    E --> L["UE/Lyra dedicated-server practice"]
```

## Recommended Priority for This Wiki Owner

For a traditional backend developer moving into game backend work, use this priority:

1. GAMES002, selected GAMES001, and GAMES101 fundamentals.
2. GAMES104 in depth, especially lectures 1–3, 13–20.
3. A working Unreal/Lyra dedicated-server loop alongside the lectures.
4. Selected GAMES103 for physics authority and collision vocabulary.
5. Selected GAMES106/GAMES202 for client constraints and cross-team communication.
6. The remaining courses as role-driven specializations.

## See Also

- [Backend to Game-Backend Learning Path](backend-to-game-engine-learning-path.md)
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
