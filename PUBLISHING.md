# Publication runbook

This workspace contains the course repository beside a 100+ GiB Lyra checkout,
6.8 GiB of downloaded course material, native build trees, and host-local
evidence. Publication therefore uses an explicit allowlist. Never run
`git add .`, `git add -A`, or a blanket `git add assignments` here.

## Intended public tree

Publish these repository-level files and knowledge-base sources:

- `README.md`, `PUBLISHING.md`, `LICENSE`, `THIRD_PARTY_NOTICES.md`, and
  `.gitignore`;
- `assignments/README.md`, `assignments/SOURCE_MATERIALIZATION.md`, and
  `assignments/manifest.json`;
- Python utilities under `tools/`;
- the authored `wiki/` articles, index, and log;
- lightweight Markdown/JSON provenance under `raw/games-courses/`, including
  `raw/games-courses/metadata/`, but never `raw/games-courses/assets/`.

Course implementations use these boundaries:

- GAMES002, GAMES101, GAMES102, GAMES105, GAMES201, GAMES202, and GAMES401:
  publish source, tests, small evidence, and retained licenses, subject to the
  root ignore rules. Official handout PDFs, caches, generated build trees, host
  logs, and the 155 MiB GAMES105 BAM are excluded. GAMES202 retains TBB's
  versioned `ext/tbb/build/` make fragments and platform scripts; despite its
  name, that directory is an upstream source input rather than generated output.
- GAMES103: publish the headless implementation, tests, results, Unity C# and
  asmdef source, package/project metadata, and Python tooling. Reacquire the
  official scenes, meshes, materials, and Unity packages from the source
  inventory.
- GAMES104: publish the portable implementation plus the exact Piccolo overlay
  files listed below. Do not publish copied engine assets, SDKs, LLVM, or
  platform binaries.
- GAMES106: publish the implementation, tests, evidence, QEM framework, Vulkan
  source/dependencies, homework shaders/textures, Buster Drone, HW4 model files,
  and Yokohama source/ASTC cubemaps. Omit Android/examples/Xcode demos,
  prebuilt libraries, Sponza, Cerberus, HDR packs, and upstream PDFs.
- GAMES301: publish the portable implementation, samples, tests, results, and
  narrow native formula smoke. Omit the unlicensed recovered Qt viewer.

The GAMES104 Piccolo overlay is exactly:

```text
assignments/games104/piccolo/pa01/README.md
assignments/games104/piccolo/pa01/LICENSE
assignments/games104/piccolo/pa02/README.md
assignments/games104/piccolo/pa02/LICENSE
assignments/games104/piccolo/pa02/engine/asset/global/rendering.global.json
assignments/games104/piccolo/pa02/engine/asset/texture/lut/custom_warm_lut.png
assignments/games104/piccolo/pa02/engine/shader/glsl/color_grading.frag
assignments/games104/piccolo/pa02/engine/shader/include/constants.h
assignments/games104/piccolo/pa03/README.md
assignments/games104/piccolo/pa03/LICENSE
assignments/games104/piccolo/pa03/engine/source/runtime/function/animation/animation_FSM.cpp
assignments/games104/piccolo/pa03/engine/source/runtime/function/animation/pose.cpp
assignments/games104/piccolo/pa03/engine/source/runtime/function/controller/character_controller.cpp
assignments/games104/piccolo/pa04/README.md
assignments/games104/piccolo/pa04/LICENSE
assignments/games104/piccolo/pa04/engine/source/editor/source/editor_ui.cpp
assignments/games104/piccolo/pa04/engine/source/runtime/function/framework/component/motor/motor_component.cpp
assignments/games104/piccolo/pa04/engine/source/runtime/resource/res_type/components/motor.h
```

The GAMES106 runtime asset exception is exactly:

```text
assignments/games106/vulkan/data/Roboto-Medium.ttf
assignments/games106/vulkan/data/buster_drone/
assignments/games106/vulkan/data/models/cube.gltf
assignments/games106/vulkan/data/models/sphere.gltf
assignments/games106/vulkan/data/models/teapot.gltf
assignments/games106/vulkan/data/models/torusknot.gltf
assignments/games106/vulkan/data/models/venus.gltf
assignments/games106/vulkan/data/textures/cubemap_yokohama_rgba.ktx
```

`assignments/games106/vulkan/data/homework/` is included normally and already
contains the compressed HW4 cubemap. The public tree intentionally cannot run
HW5's original renderer until the omitted Cerberus/HDR assets are restored.

## Index audit

After staging only the allowlist, run:

```sh
git diff --cached --check

git diff --cached --name-only | rg \
  '^(LyraStarterGame/|raw/(game-engine-architecture|games-courses/assets)/|assignments/_verification/|tmp/|docs/superpowers/|\.code-review-graph/)'

git diff --cached --name-only | rg \
  '(^|/)(\.venv|__pycache__|\.pytest_cache|build|CMakeFiles|node_modules)(/|$)|\.(pyc|o|a|dylib|so|dll|exe|lib)$' | \
  rg -v '^assignments/games202/hw2/prt-precompute/ext/tbb/build/'

git grep --cached -n -F "$HOME"
git ls-files --stage | awk \
  '$1 == "160000" { print; bad=1 } END { exit bad }'
```

The path, cache/binary, absolute-path, and gitlink checks must produce no
matches. Audit staged file size separately:

```sh
git diff --cached --name-only -z --diff-filter=ACMR |
while IFS= read -r -d '' file; do
  test -f "$file" || continue
  size=$(stat -f %z "$file")
  if test "$size" -ge 52428800; then
    printf '%12d %s\n' "$size" "$file"
  fi
done | sort -nr
```

No staged file may reach GitHub's 100 MiB limit; every file above 50 MiB needs
an explicit license and necessity review.

Finally, export the staged index—not the dirty workspace—and run the default
manifest gate plus course-specific tests from that export. This catches missing
files that untracked local assets would otherwise hide:

```sh
snapshot=$(mktemp -d /tmp/games-series-index.XXXXXX)
git checkout-index --all --prefix="$snapshot/"
uv run --python 3.12 python "$snapshot/tools/verify_games_assignments.py" \
  --root "$snapshot"
```
