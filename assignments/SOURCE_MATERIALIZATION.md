# Source materialization for a public clone

The public repository is intentionally a **slim, executable study copy**. It
contains authored solutions, deterministic tests, small evidence artifacts, and
third-party code only where a retained license supports publication. It does not
mirror every course PDF, starter archive, repository snapshot, model pack,
password-gated dataset, prebuilt SDK, or host build product.

That separation is deliberate:

- `assignments/` is the working solution tree.
- `raw/games-courses/assets/` is an ignored, local evidence archive for bytes
  acquired from their publishers.
- [`raw/games-courses/metadata/assignment-source-records.json`](../raw/games-courses/metadata/assignment-source-records.json)
  is the publishable reacquisition contract: upstream URL, exact destination,
  byte or tree size, SHA-256, and a Git commit/source subpath where applicable.
- [`assignments/manifest.json`](manifest.json) connects each assignment to those
  source records and keeps portable and original-framework verification separate.

The immutable 2026-07-15 recovery note describes the initial 28-object
acquisition pass. The current metadata contract expands it to 55 records; the
historical raw note is preserved rather than rewritten after later recovery work.

The root [`LICENSE`](../LICENSE) does not relicense course material or upstream
frameworks. Read [`THIRD_PARTY_NOTICES.md`](../THIRD_PARTY_NOTICES.md) and retain
the license beside every redistributable framework. Material acquired only for
personal study should stay in ignored paths and out of commits.

## Metadata-backed and strict verification

From the repository root, the normal publication gate is:

```sh
uv run --python 3.12 python tools/verify_games_assignments.py --root .
```

This default mode validates the manifest, the solution paths, every metadata
record, and the one-to-one relationship between manifest source references and
the inventory. Missing files below `raw/games-courses/assets/` are allowed. A
clean public clone should therefore report `Source assets: metadata-backed`.

After restoring **all** manifest-referenced source assets, enable strict mode:

```sh
uv run --python 3.12 python tools/verify_games_assignments.py \
  --root . --require-assets
```

Strict mode requires every recorded path and checks its kind, logical size, and
SHA-256. File records use an ordinary byte hash; directory records use the
verifier's deterministic, mode-aware tree hash. The strict command has no
per-course filter, so a partially materialized archive is expected to report the
still-missing records from other courses.

To inspect only one course before acquiring anything, query the inventory rather
than guessing a filename or revision:

```sh
python3 - games106 <<'PY'
import json
import sys
from pathlib import Path

course = sys.argv[1].lower()
inventory = json.loads(
    Path("raw/games-courses/metadata/assignment-source-records.json")
    .read_text(encoding="utf-8")
)
for record in inventory["records"]:
    if f"/{course}/" not in record["expected_path"]:
        continue
    print(record["expected_path"])
    for key in ("source_url", "commit", "ref", "source_subpath",
                "size_bytes", "sha256", "alternate_sources"):
        if key in record:
            print(f"  {key}: {record[key]}")
PY
```

Use `source_url` as the publisher location, `commit`/`ref` for an exact Git
snapshot, and `source_subpath` when only one file from that snapshot is expected.
Place the result at `expected_path`; do not unpack an archive in place when the
record expects the archive itself. A URL in the inventory records provenance,
not a promise that the endpoint still works anonymously or at the present date.

For a file, `shasum -a 256 path` is a useful immediate check. For a directory,
use the strict verifier: a normal clone with `.git/`, a different checkout, or a
missing separately sourced runtime asset will not match the recorded tree.
[`tools/acquire_games_assignments.py`](../tools/acquire_games_assignments.py) is
an **offline auditor**, not a downloader. Its full-archive expectations and the
historical acquisition outcome are documented in the
[`source-recovery record`](../raw/games-courses/2026-07-15-games-assignment-source-recovery.md).

## Course-specific boundaries

### GAMES101: keep the ten official source objects immutable

The C++ solutions and their small runtime models are in the public clone. The
official prompts/starter archives are not required by the portable suite or by
the checked CMake projects; they are reference evidence and remain under:

```text
raw/games-courses/assets/games101/assignments/pa0.zip
raw/games-courses/assets/games101/assignments/Assignment1.zip
raw/games-courses/assets/games101/assignments/Assignment2.zip
raw/games-courses/assets/games101/assignments/Assignment3.zip
raw/games-courses/assets/games101/assignments/Assignment4.zip
raw/games-courses/assets/games101/assignments/Assignment5.zip
raw/games-courses/assets/games101/assignments/PA6.zip
raw/games-courses/assets/games101/assignments/PA7-1.zip
raw/games-courses/assets/games101/assignments/assignment8.zip
raw/games-courses/assets/games101/assignments/Final_Project.pdf
```

Acquire the exact bytes from the URLs in the inventory and leave the ZIPs as
ZIPs. Do not expand them over `assignments/games101/`: that tree contains the
completed implementations, while `raw/` is immutable evidence. The solution
suite remains:

```sh
uv run --with pytest pytest assignments/games101/tests -q
```

The per-homework original CMake commands are recorded verbatim in the
[`assignment manifest`](manifest.json).

### GAMES103: retain the completed script overlay; materialize scenes separately

The public clone contains Unity project/package settings plus the completed C#
script overlay and GUID metadata at `assignments/games103/UnityProject`. It is
not a fully imported scene/asset project. Raw source material consists of eight
records below:

```text
raw/games-courses/assets/games103/repositories/GAMES103/HW1/lab1.pdf
raw/games-courses/assets/games103/repositories/GAMES103/HW1/作业1：bunny.unitypackage
raw/games-courses/assets/games103/repositories/GAMES103/HW2/lab2.pdf
raw/games-courses/assets/games103/repositories/GAMES103/HW2/cloth.unitypackage
raw/games-courses/assets/games103/repositories/GAMES103/HW3/lab3.pdf
raw/games-courses/assets/games103/repositories/GAMES103/HW3/house.unitypackage
raw/games-courses/assets/games103/repositories/GAMES103/HW4/lab4.pdf
raw/games-courses/assets/games103/repositories/GAMES103/HW4/wave.unitypackage
```

Six records come from `games-webinar/GAMES103` at commit
`a4e7e8a586568149cc75be1fc36baa8f216106ad`; the HW2 and HW3 package records
name their direct publisher URLs. Use each record's `source_subpath` and hash.
The public tree retains completed C# scripts and their `.meta` GUIDs, but not
the imported `.unity` scenes, meshes, materials, or package payloads. Import the
audited packages into a clean comparison project, then copy only the missing
non-code assets into `assignments/games103/UnityProject/Assets/GAMES103/`.
Do not overwrite the completed `.cs` or `.cs.meta` files. A partial scene copy
is rejected by the static binding audit.

The portable/static gates do not need Unity:

```sh
PYTHONDONTWRITEBYTECODE=1 uv run --with pytest --with numpy \
  pytest assignments/games103/tests -q
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover \
  -s assignments/games103/UnityProject/Tools -p 'test_*.py' -v
```

The original project is pinned to Unity `2022.3.74f1` (`f81e190e19ca`). Its
exact batch command and the recorded unsuccessful editor-availability check are
in [`games103/README.md`](games103/README.md). Source materialization does not
turn that `not_run` lane into a pass; the named editor must actually install and
run the tests.

### GAMES104: restore each Piccolo overlay from its own pinned branch

PA01 through PA03 are not older copies of the PA04 tree. The official repository
published a distinct assignment branch for each starter. The exact mapping is:

| Assignment | Upstream ref / commit | Audited raw snapshot | Solution overlay |
| --- | --- | --- | --- |
| PA01 | `games104/homework01-build` / `ffa910856f9f9869d1d02bde7f22362d8a50b312` | `raw/games-courses/assets/games104/repositories/Piccolo-homework01-build` | `assignments/games104/piccolo/pa01` |
| PA02 | `games104/homework02-rendering` / `381c55486ccec3c50e1adca6cdeb08405fc2d816` | `raw/games-courses/assets/games104/repositories/Piccolo-homework02-rendering` | `assignments/games104/piccolo/pa02` |
| PA03 | `games104/homework03-animation-physics` / `b46af1a2b998b5976063b7a6b091cdd1bb62ccca` | `raw/games-courses/assets/games104/repositories/Piccolo-homework03-animation-physics` | `assignments/games104/piccolo/pa03` |
| PA04 | course-era tree / `214542257eeda28b09495fe38910d42fa2ba48b4` | `raw/games-courses/assets/games104/repositories/Piccolo` | `assignments/games104/piccolo/pa04` |

Recover the exact commits from `https://github.com/BoomingTech/Piccolo.git` as
Git archives without nested `.git` metadata, then let `--require-assets`
authenticate them. The commits, Git tree IDs, sizes, and tree hashes are retained
in the
[`GAMES104 branch-recovery record`](../raw/games-courses/2026-07-15-games104-homework-branch-recovery.md).

The public repository retains the portable implementation and the 18 native
overlay files enumerated in [`PUBLISHING.md`](../PUBLISHING.md). It omits the
rest of each Piccolo branch, including ordinary configure-time source files as
well as bulky runtime/toolchain content. Once the four raw snapshots pass strict
verification, restore every missing file from its matching branch with
`--ignore-existing`. This fills the framework around the audited solution files
without overwriting any overlay:

```sh
restore_piccolo_tree() {
  source_tree="$1"
  solution_tree="$2"
  mkdir -p "$solution_tree"
  rsync -a --ignore-existing --exclude '.git/' \
    "$source_tree/" "$solution_tree/"
}

restore_piccolo_tree \
  raw/games-courses/assets/games104/repositories/Piccolo-homework01-build \
  assignments/games104/piccolo/pa01
restore_piccolo_tree \
  raw/games-courses/assets/games104/repositories/Piccolo-homework02-rendering \
  assignments/games104/piccolo/pa02
restore_piccolo_tree \
  raw/games-courses/assets/games104/repositories/Piccolo-homework03-animation-physics \
  assignments/games104/piccolo/pa03
restore_piccolo_tree \
  raw/games-courses/assets/games104/repositories/Piccolo \
  assignments/games104/piccolo/pa04
```

Each overlay retains the upstream MIT license, beginning with
[`pa01/LICENSE`](games104/piccolo/pa01/LICENSE). Materialization alone does not
remove the platform boundary: the course snapshot targets x86_64 macOS 10.15+
and an Xcode 12.3-era toolchain, while the legacy `meta_parser` is not established
as working on this Apple Silicon/Xcode 26.6 host. The PA01 original command is:

```sh
cmake -S assignments/games104/piccolo/pa01 \
  -B build/games104-pa01 -G Xcode
cmake --build build/games104-pa01 --config Release --target PilotEditor
```

PA02 through PA04 use their corresponding overlay paths and still require the
interactive checks described in the manifest and course reports.

### GAMES105: materialize `test.bam` separately from the Python environment

The source tree is pinned to GAMES105 commit
`442b13ad9c50544889236d6541358c9c752f8458`. Portable tests use the public
solution copy and an isolated `uv` project:

```sh
uv sync --project assignments/games105
uv run --project assignments/games105 \
  pytest assignments/games105/tests -q
```

The official Panda3D skinning smoke additionally needs the 155,475,267-byte BAM
file. It is intentionally ignored because it exceeds GitHub's normal 100 MiB
per-file limit. Its exact source, size, and SHA-256 are retained in
[`ASSET-PROVENANCE.md`](games105/labs/material/ASSET-PROVENANCE.md). If the
audited raw GAMES105 snapshot has been restored, materialize the runtime copy
with:

```sh
mkdir -p assignments/games105/labs/material
cp raw/games-courses/assets/games105/repositories/GAMES-105/labS/material/test.bam \
  assignments/games105/labs/material/test.bam
shasum -a 256 assignments/games105/labs/material/test.bam
```

The expected digest is
`6a4ff2cb6c7e447076a24496c9b25d64f1f21ff61280e488d8fa10bb63f052a6`.
Then the genuine offscreen viewer lane is:

```sh
uv run --project assignments/games105 python \
  assignments/games105/tools/run_original_smokes.py \
  --lab labs --window offscreen --frames 12 \
  --output-dir assignments/games105/original-smoke
```

The framework's BSD 3-Clause notice is retained at
[`games105/LICENSE`](games105/LICENSE). Keep the BAM local even after the smoke
passes.

### GAMES106: system Vulkan on macOS, local asset restoration, NVIDIA HW2

The public clone keeps the Vulkan source, vendored GLM headers, homework shaders,
Buster Drone, and the HW4 cube/sphere/teapot/torusknot/venus and Yokohama assets.
It omits prebuilt `vulkan/libs`, Cerberus, the `gcanyon` HDR cubemap, Sponza, and
the rest of the upstream Vulkan asset pack. In particular, checked historical
framebuffer evidence does not make an asset-free clone able to recapture HW5.

On Apple Silicon, use system/Homebrew Vulkan components rather than the omitted
Linux/Windows prebuilt libraries:

```sh
brew install uv cmake ninja glslang spirv-tools \
  molten-vk vulkan-headers vulkan-loader vulkan-validationlayers
```

[`verify_macos.sh`](games106/verify_macos.sh) expects the Homebrew paths
`/opt/homebrew/include`, `/opt/homebrew/lib/libvulkan.dylib`,
`/opt/homebrew/opt/molten-vk/etc/vulkan/icd.d/MoltenVK_icd.json`,
`/opt/homebrew/share/vulkan/explicit_layer.d`, and
`/opt/homebrew/opt/vulkan-validationlayers/lib`. Installing packages is not
verification; the script must find those paths, compile all 17 supported shader
pairs, build, and reproduce the captures.

Before attempting HW5, check the two intentionally omitted runtime groups:

```sh
test -f assignments/games106/vulkan/data/models/cerberus/cerberus.gltf
test -f assignments/games106/vulkan/data/models/cerberus/albedo.ktx
test -f assignments/games106/vulkan/data/models/cerberus/normal.ktx
test -f assignments/games106/vulkan/data/models/cerberus/ao.ktx
test -f assignments/games106/vulkan/data/models/cerberus/metallic.ktx
test -f assignments/games106/vulkan/data/models/cerberus/roughness.ktx
test -f assignments/games106/vulkan/data/textures/hdr/gcanyon_cube.ktx
```

The reproducible local route is to acquire and strictly verify
`raw/games-courses/assets/games106/repositories/games106` at commit
`3893e571fbb2f55590d17e15eb80e4c032ecd9b8`, including its recorded
Vulkan-Assets components at commit
`a27c0e584434d59b7c7a714e9180eefca6f0ec4b`. Then restore the omitted HW5
assets without overwriting source:

```sh
mkdir -p assignments/games106/vulkan/data/models/cerberus
mkdir -p assignments/games106/vulkan/data/textures/hdr
rsync -a --ignore-existing \
  raw/games-courses/assets/games106/repositories/games106/data/models/cerberus/ \
  assignments/games106/vulkan/data/models/cerberus/
rsync -a --ignore-existing \
  raw/games-courses/assets/games106/repositories/games106/data/textures/hdr/ \
  assignments/games106/vulkan/data/textures/hdr/
```

The framework's existing [`data/README.md`](games106/vulkan/data/README.md) and
`download_assets.py` name the full upstream asset pack as an alternative. This
guide does not assert that its legacy anonymous download endpoint currently
succeeds; review the source and terms before using it. Do not commit a locally
restored model/texture pack.

With HW5 assets present, the macOS original gate is:

```sh
bash assignments/games106/verify_macos.sh
```

MoltenVK translates the supported Vulkan work to Metal, but it does not expose
`VK_NV_shading_rate_image`. HW2 additionally needs the omitted Sponza group:

```sh
mkdir -p assignments/games106/vulkan/data/models/sponza
rsync -a --ignore-existing \
  raw/games-courses/assets/games106/repositories/games106/data/models/sponza/ \
  assignments/games106/vulkan/data/models/sponza/
```

Its original gate must run on a compatible NVIDIA Vulkan host:

```sh
cmake -S assignments/games106/vulkan -B build/games106-vulkan \
  -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build build/games106-vulkan --target homework2 --parallel
VK_ICD_FILENAMES=/path/to/nvidia_icd.json \
  build/games106-vulkan/bin/homework2 \
  --validation --benchmark --benchwarmup 0 --benchruntime 5 \
  --benchfilename games106-hw2-nvidia.csv \
  --screenshot games106-hw2.ppm --screenshotframe 60
```

Until that command executes on the named hardware, HW2 remains
`external_platform_required`. See the
[`HW2 guide`](games106/vulkan/hw2/README.md), the Vulkan framework
[`LICENSE.md`](games106/vulkan/LICENSE.md), the mesh simplifier
[`LICENSE`](games106/mesh-simplification/hw3/LICENSE), and Buster Drone's
[`CC BY-NC 4.0 attribution`](games106/vulkan/data/buster_drone/LICENSE.md).

### GAMES202 HW5: the prompt archive is public; the example sequence is gated

The strict source record for HW5 is the public prompt/starter ZIP at:

```text
raw/games-courses/assets/games202/assignments/GAMES202-homework5.zip
```

That file is not the 1.4 GB EXR/matrix example sequence. The historical recovery
record confirms that the published Baidu extraction code exposed `examples.zip`,
but anonymous download negotiation failed and the dataset was **not retained**.
Accordingly, neither the public clone nor `--require-assets` pretends to possess
it. Do not bypass access controls or substitute invented frames.

The native algorithm and synthetic CTest remain runnable without the dataset:

```sh
cmake -S assignments/games202/hw5/denoiser \
  -B /tmp/games202-hw5 -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build /tmp/games202-hw5 --parallel
ctest --test-dir /tmp/games202-hw5 --output-on-failure
```

If you later obtain the official sequence through a normal authorized download,
leave it uncommitted and place its input frames under
`assignments/games202/hw5/denoiser/examples/box/input`. Then run the exact CLI:

```sh
mkdir -p assignments/games202/hw5/denoiser/examples/box/output
/tmp/games202-hw5/Denoise \
  assignments/games202/hw5/denoiser/examples/box/input \
  assignments/games202/hw5/denoiser/examples/box/output 20
```

Only a successful run on that genuine sequence can move the dataset lane from
`not_run`. The denoiser's retained MIT notice is
[`hw5/denoiser/LICENSE`](games202/hw5/denoiser/LICENSE).

### GAMES301: optionally materialize the omitted Qt 5 viewer

The recovered Qt/PolyMesh viewer has no retained redistribution license, so the
public repository deliberately omits `assignments/games301/original/framework/`.
The authorized private workspace keeps the original 105,816-byte archive at
`raw/games-courses/assets/games301/surface_framework_cmake.zip`; its recovery
from the official USTC endpoint is recorded in the
[`2026-07-13 recovery notes`](../raw/games-courses/2026-07-13-games-course-ingest-recovery-notes.md).
This supplemental ZIP is not one of the four assignment source records, so
strict manifest verification covers `homework1.pdf` through `homework4.pdf`,
not the viewer.

If you are authorized to use that local archive, extract it without committing
the result:

```sh
mkdir -p assignments/games301/original/framework
unzip -q raw/games-courses/assets/games301/surface_framework_cmake.zip \
  -d assignments/games301/original/framework
```

Its unresolved dependency is Qt 5 with OpenGL support. The historical macOS
build attempt was:

```sh
cmake -S assignments/games301/original/framework/Surface_Framework_Cmake \
  -B assignments/games301/build-framework -G Ninja \
  -DCMAKE_PREFIX_PATH=/opt/homebrew/opt/qt@5/lib/cmake
cmake --build assignments/games301/build-framework --parallel
```

`brew install qt@5` was attempted on the recorded host, but the bottle download
did not complete; the extracted archive may also need local CMake portability
repairs, and no successful viewer build is claimed. The portable NumPy
assignments and the narrow AppleClang/Eigen formula smoke are separate lanes and
must not be relabeled as the Qt viewer. See
[`games301/README.md`](games301/README.md) for their exact commands and scope.

## Final checklist

1. Keep downloaded bytes in `raw/games-courses/assets/` or the explicitly named
   ignored runtime location.
2. Match `expected_path`, `commit`/`ref`, `source_subpath`, size, and hash from
   the inventory; never substitute a similarly named current release.
3. Preserve upstream license and attribution files, and do not assume the root
   MIT license covers course material.
4. Run the default manifest gate in every clone.
5. Run `--require-assets` only when the complete raw archive has been restored.
6. Treat a system package install, source checkout, or historical evidence file
   as preparation—not as proof that an original framework, GPU extension, or
   gated dataset lane passed on the current machine.
