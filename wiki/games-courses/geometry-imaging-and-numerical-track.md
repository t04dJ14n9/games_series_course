# GAMES Geometry, Imaging, and Numerical Track

> Sources: GAMES102/203/204/301/302 instructors, Unknown
> Raw: [GAMES102](../../raw/games-courses/games102-official-course-materials.md); [GAMES203](../../raw/games-courses/games203-official-course-materials.md); [GAMES204](../../raw/games-courses/games204-official-course-materials.md); [GAMES301](../../raw/games-courses/games301-official-course-materials.md); [GAMES302](../../raw/games-courses/games302-official-course-materials.md); [initial recovery notes](../../raw/games-courses/2026-07-13-games-course-ingest-recovery-notes.md); [GAMES203 PDF validation recovery](../../raw/games-courses/2026-07-13-games203-pdf-validation-recovery.md); [lecture-gap recovery](../../raw/games-courses/2026-07-15-games-lecture-gap-recovery.md)
> Updated: 2026-07-15

## Overview

These five courses cover how geometry is represented, processed, reconstructed, parameterized, and joined to numerical simulation, plus how images are formed and computationally recovered. They are electives for most game-backend roles but become valuable around asset pipelines, world building, collision/navigation geometry, digital twins, user-generated content, scanning, and simulation tooling.

## Track Map

| Course | Core question | Game-engine connection |
|---|---|---|
| GAMES102 | How do we represent and process shapes? | Mesh topology, editing, simplification, parameterization, geometry homework/frameworks |
| GAMES203 | How do we reconstruct and understand 3D scenes? | Scanning, registration, point clouds, surface reconstruction, SfM/MVS, learned 3D representations |
| GAMES204 | How do optics, sensors, and algorithms jointly form images? | Camera/sensor simulation, inverse problems, computational capture, AR/VR pipelines |
| GAMES301 | How do we map surfaces while controlling distortion? | UV-like mappings, meshing, correspondence, geometry processing tools |
| GAMES302 | How can geometry and numerical analysis share a representation? | CAD/CAE-style simulation, domain parameterization, FEM/IGA, shape/topology optimization |

The private workspace archive verified all 24 numbered GAMES204 lecture PDFs plus the guest lecture from the course's official public folder. The public repository retains their provenance manifests, not the PDF bytes. After authorized reacquisition, start with lectures 1, 4–6, 10–15, and 24 if your interest is camera simulation, image pipelines, inverse problems, or synthetic-data tooling.

## Recommended Entry Points

- Asset/content platform engineer: GAMES102 → selected GAMES301.
- Scanned worlds or digital twins: GAMES203 → GAMES102.
- Camera/AR/VR backend or synthetic data: GAMES204 → GAMES203.
- Engineering simulation: GAMES301 → GAMES302 → GAMES401.
- General dedicated-server engineer: survey GAMES102 data structures and defer the rest.

## Backend-Relevant Questions

- Which geometry is source, derived, cooked, streamed, or regenerated?
- Which representation supports rendering, collision, navigation, physics, and server relevancy?
- Is a transformation lossless, deterministic, and versioned?
- How are large assets chunked, cached, validated, and distributed?
- Can user-generated geometry be trusted, or must it be sandboxed and recooked?
- Which offline computation prevents expensive runtime work?

## Suggested Artifact

Take one mesh asset and document its journey: source format → import → validation → coordinate/unit conversion → simplification/LODs → collision/nav derivatives → cooking → package/chunk → client load. Mark which products the dedicated server actually needs and how versions are kept compatible.

## Archive Integrity Note

Four GAMES203 assigned-reading endpoints returned HTML under `.pdf` names. Valid academic-mirror copies are recorded in the raw PDF validation recovery note referenced above. Use those replacement links for Bernardini/Rushmeier, Hoppe et al., Pauly et al., and Singer.

## See Also

- [GAMES101 Foundations Study Guide](games101-foundations-study-guide.md)
- [Toolchain and Rendering-Pipeline Track](toolchain-and-rendering-pipeline-track.md)
- [Simulation and Animation Track](simulation-and-animation-track.md)
