# Third-party notices

This repository contains or works with course frameworks, sample code,
dependencies, and assets that are not covered by the root `LICENSE`. This file
is an orientation aid, not a replacement for the license and attribution file
beside each work. When they differ, the upstream file controls.

## Course and framework code with explicit licenses

| Location | Upstream work | License / attribution |
| --- | --- | --- |
| `assignments/games104/piccolo/pa01` through `pa04` | Pilot Engine / Piccolo, Contributors to the Pilot Engine | MIT; each overlay retains its own `LICENSE`, beginning with [`pa01/LICENSE`](assignments/games104/piccolo/pa01/LICENSE). Bundled assets and toolchains are not published here. |
| `assignments/games105` | GAMES105 framework | BSD 3-Clause; see [`assignments/games105/LICENSE`](assignments/games105/LICENSE). |
| `assignments/games106/vulkan` | Sascha Willems Vulkan examples and the GAMES106 derivative framework | MIT; see [`assignments/games106/vulkan/LICENSE.md`](assignments/games106/vulkan/LICENSE.md). Modified files retain upstream attribution. |
| `assignments/games106/mesh-simplification/hw3` | GAMES106-HW5 mesh-simplification framework, Wenbo Chen | MIT; see [`assignments/games106/mesh-simplification/hw3/LICENSE`](assignments/games106/mesh-simplification/hw3/LICENSE). |
| `assignments/games202/hw1/webgl`, `hw2/viewer`, and `hw4/kulla-conty` | GAMES202 WebGL frameworks, Lingqi Yan | MIT-style grants retained in each subtree: [`hw1`](assignments/games202/hw1/webgl/LICENSE), [`hw2`](assignments/games202/hw2/viewer/LICENSE), and [`hw4`](assignments/games202/hw4/kulla-conty/LICENSE). |
| `assignments/games202/hw5/denoiser` | GAMES202 denoiser framework | MIT; see [`assignments/games202/hw5/denoiser/LICENSE`](assignments/games202/hw5/denoiser/LICENSE). |
| `assignments/games401` overlays | PeriDyno, pinned for GAMES401 at commit `8126fe2ee7f44f40acb5378abddae0298ff287ec` | Apache License 2.0; the exact upstream license is preserved at [`assignments/games401/LICENSE`](assignments/games401/LICENSE). |

Course implementations derived from those frameworks remain subject to their
upstream terms in addition to any separable original contribution.

## Vendored dependencies and sample assets

- The GAMES101 HW8 CGL tree includes GLEW and GLFW. Their retained notices are
  [`GLEW LICENSE.txt`](assignments/games101/hw8/CGL/deps/glew/LICENSE.txt) and
  [`GLFW COPYING.txt`](assignments/games101/hw8/CGL/deps/glfw/COPYING.txt).
- The GAMES106 Vulkan tree includes GLM (MIT or Happy Bunny), Dear ImGui (MIT),
  tinygltf (MIT), and KTX-Software (primarily Apache 2.0 with component-specific
  exceptions). Consult [`GLM`](assignments/games106/vulkan/external/glm/copying.txt),
  [`Dear ImGui`](assignments/games106/vulkan/external/imgui/LICENSE.txt),
  [`tinygltf`](assignments/games106/vulkan/external/tinygltf/LICENSE), and the
  [`KTX license and notice`](assignments/games106/vulkan/external/ktx/LICENSE.md).
- The Buster Drone sample is by LaVADraGoN under CC BY-NC 4.0. Its attribution
  and source link are in
  [`data/buster_drone/LICENSE.md`](assignments/games106/vulkan/data/buster_drone/LICENSE.md).
- The Sponza, Cerberus, and HDR environment packs are intentionally omitted
  from the public tree. Reacquire them from the upstream Vulkan asset pack and
  preserve the notices shipped with that pack.
- GAMES202 HW2 contains Eigen, NanoGUI and its dependencies, OpenEXR, TBB,
  spherical-harmonics code, and other components. Their `LICENSE`, `COPYING`,
  and notice files remain in their respective `ext/` subtrees and must be
  preserved with redistributed copies.

Other runtime dependencies installed by `uv`, Homebrew, Unity Hub, Vulkan SDK,
or system package managers are not distributed by this repository and remain
under their own package licenses.

## Course materials without a blanket repository license

Official lecture decks, assignment handouts, starter archives, Unity packages,
models, textures, example datasets, and copied course repositories are not
placed under the root MIT license. Unless an explicit upstream license says
otherwise, no redistribution permission is asserted here. They are fetched
from their official publishers for personal study and kept in the ignored
`raw/games-courses/assets/` archive.

This boundary applies in particular to recovered materials for GAMES001–003,
GAMES101–106, GAMES201–204, GAMES301–302, and GAMES401. The provenance manifests
under `raw/games-courses/` identify the source URLs and, where applicable, exact
Git revisions and hashes. Video links are indexed rather than mirrored;
password-gated or unavailable material is not redistributed or reconstructed.

Trademarks and course names belong to their respective owners. Inclusion here
does not imply endorsement by GAMES, the instructors, Epic Games, Unity,
Khronos, NVIDIA, or any upstream project.
