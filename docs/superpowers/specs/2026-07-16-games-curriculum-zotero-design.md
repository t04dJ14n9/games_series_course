# GAMES Curriculum and Zotero Library Design

**Date:** 2026-07-16

**Status:** Approved by the user on 2026-07-16

## Objective

Turn the complete local GAMES-series archive into a practical curriculum for a
traditional backend engineer moving into game-backend development, and make
every valid reading document locally consumable from Zotero without duplicate
imports.

## Scope

The curriculum covers the sixteen archived courses GAMES001, 002, 003,
101-106, 201-204, 301-302, and 401. The core route is eighteen weeks at nine to
twelve hours per week. It integrates selected readings from *Game Engine
Architecture*, the local Unreal/Lyra dedicated-server project, and the 58
public assignment artifacts already tracked in `assignments/manifest.json`.

The Zotero scope is every valid PDF, PPTX, or DOCX below
`raw/games-courses/assets/`, including lecture decks, assignment briefs,
supplemental papers, and documentation embedded in recovered repositories.
Repositories, source archives, videos, executables, and datasets remain in the
raw filesystem and are referenced by the curriculum rather than imported as
reading documents.

## Authoritative Inputs

- Sixteen immutable course manifests in `raw/games-courses/`.
- The current raw asset tree in `raw/games-courses/assets/`.
- `raw/games-courses/2026-07-15-games-lecture-gap-recovery.md` for recovered
  lecture-note coverage.
- `raw/games-courses/metadata/assignment-source-records.json` for assignment
  source checksums and materialization state.
- `assignments/manifest.json` for assignment states and platform gates.
- The existing wiki articles under `wiki/games-courses/`.
- The user's local Zotero library, specifically the top-level `Graphics &
  Games` collection.

The 2026-07-13 `ingest-report.json` is historical evidence, not the current
document count.

## Verified Starting State

- The archive contains 333 document paths: 301 PDF, 31 PPTX, and one DOCX.
- Four preserved GAMES203 `.pdf` paths are invalid HTTP response bodies. Valid
  recovered replacements exist and take precedence.
- The remaining 329 valid paths collapse to 313 unique SHA-256 documents across
  fourteen duplicate groups after removing sixteen redundant copies.
- Zotero 9.0.6 is running with its local API and Connector available.
- Zotero already holds exactly 22 imported GAMES101 lecture PDFs. They must be
  reused and organized, not copied again.
- The two 2026 *Game Engine Architecture* volumes and the 2019 edition already
  exist in `Graphics & Games`; the import must not copy or redistribute them.

## Curriculum Design

### Core route

The eighteen-week route prioritizes employable game-backend understanding over
numeric course order:

1. Toolchain and math on demand (weeks 1-2).
2. Spatial, rendering, and simulation foundations through GAMES101 (weeks 3-6).
3. Engine lifecycle, data pipelines, gameplay, networking, and job systems
   through GAMES104 and *Game Engine Architecture* (weeks 7-12).
4. Physics authority and determinism through selected GAMES103 material
   (weeks 13-14).
5. Client rendering constraints, Vulkan concepts, MoltenVK verification, and
   selected GAMES202 material (weeks 15-16).
6. One role specialization and a two-client dedicated-server capstone (weeks
   17-18).

Every week has exact readings, an assignment or experiment, a Lyra application,
a backend-to-engine translation prompt, and an observable exit artifact.
Watching a lecture is not completion. Completion requires evidence such as a
diagram, code trace, deterministic test, profiler capture, or failure-injection
result.

### Weekly timebox

- Three hours: lecture slides, video, or textbook reading.
- Two hours: active reconstruction, diagrams, and retrieval questions.
- Three to four hours: assignments or focused experiments.
- One to two hours: Unreal/Lyra dedicated-server application.
- One hour: evidence note, Zotero annotation, and weekly retrospective.

### Milestones

- M0: reproducible build/run/debug runbook.
- M1: spatial transforms, fixed-timestep behavior, and deterministic replay.
- M2: engine/world/object lifecycle and asset/data pipeline map.
- M3: authoritative input, validation, prediction, replication, and correction
  trace.
- M4: physics state classified as authoritative, predicted, replicated,
  derived, or cosmetic.
- M5: client/rendering timeline and truthful Vulkan/MoltenVK evidence.
- M6: dedicated server, two clients, one predicted action, observability,
  latency/loss, reconnect, and shutdown evidence.

After M6, the wiki presents role-driven specialization semesters rather than
pretending that all sixteen courses should be consumed with equal depth.

## Zotero Organization

Create this hierarchy below the existing `Graphics & Games` collection:

```text
GAMES Series Curriculum
|-- 00 - Study Plan and Index
|-- GAMES001
|-- GAMES002
|-- GAMES003
|-- GAMES101
|-- GAMES102
|-- GAMES103
|-- GAMES104
|-- GAMES105
|-- GAMES106
|-- GAMES201
|-- GAMES202
|-- GAMES203
|-- GAMES204
|-- GAMES301
|-- GAMES302
`-- GAMES401
```

Each imported document is a standalone stored-file attachment so it remains
consistent with the existing 22 GAMES101 records and is readable offline.
Each item receives a human-readable title plus searchable tags for the course,
content kind, and source SHA-256. When available, its official source URL is
stored on the attachment. A curriculum note in `00 - Study Plan and Index`
points to the wiki route and explains the collection conventions.

## Catalog and Deduplication

A deterministic Python catalog builder scans only PDF, PPTX, and DOCX files.
It validates file signatures/containers, computes SHA-256 and size, derives the
course and content kind, records aliases, and emits one canonical record per
hash. Canonical selection uses these priorities in order:

1. Valid files only.
2. Recovered-validation replacements over invalid legacy response bodies.
3. Course-level material over a duplicate embedded in a repository.
4. Non-vendor documentation over vendor manuals.
5. Shorter relative path, then lexical order for a stable tie-break.

The builder also queries the read-only Zotero local API when requested, hashes
existing attachment files, and records exact existing item keys. This is how
the 22 GAMES101 files are reused without relying on title-only matching.

## Import Execution and Recovery

The Zotero local API is read-only, so the write runs inside Zotero Desktop's
official Developer `Run JavaScript` environment. A small loader evaluates the
repository-owned importer and passes the generated catalog, workspace root,
and progress-report path.

The importer is idempotent:

- It finds or creates collections by parent and exact name.
- It reuses catalog records with a verified existing Zotero item key.
- It recognizes prior imports by the `games-sha256:<hash>` tag.
- It adds missing collections and tags to reused items.
- It writes progress after each document and catches per-document failures.
- A rerun resumes incomplete work and does not duplicate completed documents.

No raw source file is moved, renamed, or modified. Zotero creates managed
copies, requiring roughly another 2.4 GiB beyond the existing GAMES101 files.

## Wiki Changes

Merge the detailed curriculum into
`wiki/games-courses/backend-to-game-engine-learning-path.md`, because it has the
same core thesis as the existing article. Expand its Raw field to all relevant
course manifests, add the exact weekly route and Zotero consumption protocol,
and update its `Updated` date. Update the matching index row and append an
ingest entry followed by a lint entry to `wiki/log.md`.

The raw archive remains immutable. The wiki synthesizes the plan; it does not
copy textbook or slide text.

## Verification Contract

Completion requires all of the following evidence:

1. Catalog tests pass and the real catalog reports 329 valid paths, four
   invalid paths, fourteen duplicate groups, sixteen redundant copies, and 313
   unique documents.
2. Every catalog record points to a present file whose size and SHA-256 match.
3. Zotero contains the full collection hierarchy.
4. Exactly 313 unique course-document hashes are represented in those
   collections; the original 22 GAMES101 item keys remain present.
5. Every stored attachment resolves to an existing local Zotero file.
6. The import report has no failed records and a second dry run plans zero new
   imports.
7. The expanded study plan has no broken local or Raw links, remains indexed,
   and the wiki log records both the update and final lint.
8. Repository tests and publication-boundary checks pass without staging raw
   documents, Zotero storage, absolute host paths, or unrelated user files.

## Out of Scope and Honest Boundaries

- Mirroring lecture videos.
- Importing ZIP/RAR/source repositories into Zotero as reading documents.
- Replicating copyrighted textbook files into Git.
- Fabricating unavailable course prompts or the gated GAMES202 HW5 dataset.
- Claiming native CUDA/NVIDIA, legacy Piccolo, Unity-editor, Qt 5, or
  Windows-only verification from macOS portable evidence.
