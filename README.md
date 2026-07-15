# GAMES series course lab

This repository turns the public GAMES computer-graphics course series into an
executable learning path for a backend engineer moving toward game-backend and
engine work. It combines implementations, deterministic tests, selected
original-framework verification, reproducible source provenance, and a guided
wiki. The goal is to learn the contracts behind a game engine—not merely collect
slides or screenshots.

Start with the [backend-to-game-engine learning path](wiki/games-courses/backend-to-game-engine-learning-path.md),
then use the [assignment tracker](wiki/games-courses/assignment-completion-tracker.md)
as the operational source of truth.

## Current verification status

The machine-readable [assignment manifest](assignments/manifest.json) tracks
exactly 58 public artifacts across GAMES002, 101–106, 201, 202, 301, and 401.
Every artifact has a passing deterministic portable lane.

| Evidence state | Count | Meaning |
| --- | ---: | --- |
| `original_verified` | 30 | The portable checks and a genuine course/runtime path both passed. |
| `portable_verified` | 27 | Deterministic semantics pass; the original UI, dataset, OS, or toolchain lane is named but not claimed. |
| `external_platform_required` | 1 | GAMES106 HW2 is implemented and portable-tested, but its original path requires NVIDIA `VK_NV_shading_rate_image`. |

Five additional advertised task sets have `prompt_unavailable` status. They are
not counted among the 58 public artifacts, and this repository does not invent
substitute prompts for gated material.

These states are evidence levels, not grades. Read
[assignments/README.md](assignments/README.md) for the lane definitions and the
[tracker](wiki/games-courses/assignment-completion-tracker.md) for every command
and platform boundary.

## How the repository is organized

| Path | Purpose |
| --- | --- |
| [`assignments/`](assignments/) | Implementations, tests, small result artifacts, and original-framework adapters. |
| [`wiki/`](wiki/) | The reading order, course catalog, study guides, and assignment workbooks. |
| [`raw/games-courses/`](raw/games-courses/) | Lightweight official-source manifests, URLs, hashes, and recovery records. Downloaded course bytes are deliberately excluded. |
| [`tools/`](tools/) | Course-material ingestion, immutable-source auditing, and manifest validation. |
| [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) | Upstream ownership and license boundaries. |

The most useful guided views are:

1. [GAMES course catalog](wiki/games-courses/games-course-catalog.md) — all
   sixteen published course tracks and their prerequisites.
2. [GAMES101–102 workbook](wiki/games-courses/games101-102-assignment-workbook.md)
   — graphics foundations and geometry processing.
3. [Engine, animation, and graphics-pipeline workbook](wiki/games-courses/engine-animation-pipeline-assignment-workbook.md)
   — GAMES103–106, including engine state, character animation, and Vulkan.
4. [Advanced simulation and rendering workbook](wiki/games-courses/advanced-simulation-rendering-assignment-workbook.md)
   — GAMES201/202/301/401 and their numerical or hardware contracts.

## macOS graphics strategy

The source and concepts stay Vulkan-first. On Apple Silicon, supported original
examples execute through MoltenVK, which translates Vulkan calls and SPIR-V
workloads onto Metal. Portable numerical tests run before the original renderer
so an algorithm failure is distinguishable from a driver, windowing, or asset
failure.

```mermaid
flowchart LR
    A["GLSL source"] --> B["glslang: SPIR-V"]
    B --> C["Vulkan API and synchronization"]
    C --> D["MoltenVK translation on macOS"]
    D --> E["Metal"]
    E --> F["Apple GPU + deterministic framebuffer evidence"]
    C --> G["Native NVIDIA Vulkan verification"]
```

This keeps shader interfaces, resource barriers, layouts, descriptors, and
frame-graph reasoning transferable to native Vulkan. It does not pretend that
MoltenVK supplies NVIDIA-only extensions. In particular:

- GAMES106 HW0, HW1, HW4, and HW5 have MoltenVK/Metal original lanes on macOS.
- GAMES106 HW2's variable-rate-shading implementation needs compatible NVIDIA
  Vulkan hardware for its original gate.
- GAMES401 CUDA/PeriDyno execution needs an NVIDIA Linux or Windows host.
- DirectX 12, the exact Unity editor, and the legacy x86_64 Piccolo toolchain
  remain explicit original-platform boundaries where applicable.

## Quick start

Install [uv](https://docs.astral.sh/uv/), Git, and Python 3.12. CMake, Ninja,
AppleClang, browser tooling, Unity, Vulkan SDK components, or CUDA are needed only
for the corresponding original lanes.

```sh
git clone https://github.com/t04dJ14n9/games_series_course.git
cd games_series_course

# A self-contained first exercise suite.
uv run --project assignments/games102 --with pytest \
  pytest assignments/games102/tests -q
```

Do not install every course into one shared Python environment. GAMES102 has a
NumPy/SciPy geometry stack, while GAMES105 pins Panda3D and a newer NumPy stack.
The course-specific commands below intentionally isolate those dependencies.

## Portable commands by course

Run these from the repository root after restoring any source assets required by
that course. They are repeated here for convenience; the tracker remains the
authoritative per-artifact record.

```sh
# GAMES002
uv run --with pytest pytest assignments/games002/tests -q

# GAMES101
uv run --with pytest pytest assignments/games101/tests -q

# GAMES102: use its locked project environment
uv run --project assignments/games102 --with pytest \
  pytest assignments/games102/tests -q

# GAMES103
PYTHONDONTWRITEBYTECODE=1 uv run --with pytest --with numpy \
  pytest assignments/games103/tests -q
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover \
  -s assignments/games103/UnityProject/Tools -p 'test_*.py' -v

# GAMES104
uv run --with pytest --with numpy --with pillow \
  pytest assignments/games104/tests/test_games104.py -q

# GAMES105: use its locked Panda3D project environment
uv run --project assignments/games105 \
  pytest assignments/games105/tests -q

# GAMES106
PYTHONDONTWRITEBYTECODE=1 uv run --python 3.12 \
  --with pytest --with numpy --with pillow \
  pytest -q assignments/games106/tests

# GAMES201
uv run --with pytest --with numpy --with scipy --with pillow \
  pytest assignments/games201/tests/test_games201.py -q

# GAMES202
PYTHONDONTWRITEBYTECODE=1 uv run --python 3.12 \
  --with pytest --with numpy --with pillow \
  pytest -q assignments/games202/tests

# GAMES301
PYTHONDONTWRITEBYTECODE=1 uv run --with pytest --with numpy --with pillow \
  pytest assignments/games301/tests -q

# GAMES401 portable oracle; CUDA remains external
PYTHONDONTWRITEBYTECODE=1 uv run --with pytest --with numpy --with pillow \
  pytest assignments/games401/tests/test_games401.py -q
```

Use the exact original-framework commands in the
[assignment tracker](wiki/games-courses/assignment-completion-tracker.md). The
full local manifest gate is:

```sh
uv run --python 3.12 python tools/verify_games_assignments.py --root .
```

The default gate validates the 58 assignments against the publishable
55-record provenance inventory and therefore works in a slim clone without the
downloaded bytes. After restoring the ignored archive, request strict kind,
size, and SHA-256 verification with:

```sh
uv run --python 3.12 python tools/verify_games_assignments.py \
  --root . --require-assets
```

See the [source materialization guide](assignments/SOURCE_MATERIALIZATION.md)
for per-course runtime assets and platform boundaries.

## Fetch, do not redistribute, course assets

Course handouts, lecture decks, starter archives, repositories, videos, models,
and other assets remain owned by their publishers. This Git repository keeps
source URLs, pinned revisions, hashes, and authored notes; it does not use the
root license to relicense those materials. `raw/games-courses/assets/` is ignored
on purpose.

First inspect what the official course pages currently expose:

```sh
uv run --python 3.12 --with requests python \
  tools/ingest_games_courses.py --audit --root .
```

To download public files into the ignored local archive, after reviewing the
reported size and URLs:

```sh
uv run --python 3.12 --with requests python \
  tools/ingest_games_courses.py --root .
```

The ingester skips video mirroring, caps a single file at 2 GiB, caps known
downloads at 15 GiB, and preserves a 40 GiB free-space reserve. For assignment
snapshots that need an exact archive or Git revision, follow the URLs and commits
in the [publishable source inventory](raw/games-courses/metadata/assignment-source-records.json)
and [source-recovery record](raw/games-courses/2026-07-15-games-assignment-source-recovery.md),
then run the offline integrity audit:

```sh
python3 tools/acquire_games_assignments.py --root . --audit
```

Do not add downloaded course PDFs, archives, password-gated datasets, copied
repositories, or licensed model packs to a commit unless their owners explicitly
permit redistribution. Keep upstream notices with any third-party source that is
allowed to remain.

## Publication boundary

The root [MIT license](LICENSE) applies only to original contributions authored
for this repository where a file or subtree does not state different terms. It
does not cover course prompts, starter code, modified upstream frameworks,
third-party dependencies, or assets. Those retain their original terms; see
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

The explicit publication allowlist and Git ignore policy keep the separate 100+
GiB Unreal/Lyra checkout, downloaded raw archive, Python environments, native
build caches, Piccolo assets and bundled toolchains, GAMES105's 155 MiB BAM
asset, prebuilt Vulkan libraries, and host-specific logs out of this course
repository. Follow [PUBLISHING.md](PUBLISHING.md); never publish this workspace
with `git add .`.
