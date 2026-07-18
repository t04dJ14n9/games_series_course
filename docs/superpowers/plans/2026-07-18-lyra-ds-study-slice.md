# Lyra Dedicated-Server Study Slice Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Preserve a verified, local-only Lyra dedicated-server code-reading slice and remove the 103.9 GiB Unreal/Lyra checkout without publishing Epic source.

**Architecture:** A tracked JSON allowlist describes the EULA-governed files by concept. A tracked Python tool validates the allowlist, copies exact bytes into ignored `local/lyra-ds-study-slice/`, emits local study/license/hash metadata, and verifies the slice independently after the source checkout is deleted. Tracked documentation explains the reading path and recovery procedure; no copied Epic source enters Git.

**Tech Stack:** Python 3.12 standard library, `unittest`, JSON, SHA-256, Markdown, Git, macOS filesystem tools.

## Global Constraints

- Source checkout is `LyraStarterGame` at Epic Unreal Engine commit `6673776aad735f49a5ce3bbed474ffcc701e7a8e`.
- The retained source is read-only, non-runnable, and non-buildable without an authorized Unreal Engine checkout.
- Copied Epic Engine/Lyra source, generated hashes, binaries, assets, build outputs, credentials, Git objects, and private platform identifiers must never be committed or pushed.
- Existing copied bytes must match the source exactly; commentary is generated into separate local Markdown.
- The generated slice must be at most 10 MiB and must cover build target, authority/lifecycle, ownership/player state, replication, sessions/control plane, and networking configuration.
- Delete `LyraStarterGame/` only after two independent manifest checks pass.
- Preserve unrelated untracked course work.
- After deletion, free space must exceed 40 GiB, the 195-test baseline plus all new slice tests must pass, and the UE verifier must report 36 sources, nine categories, and seven articles.

## File Structure

- Modify: `.gitignore` — add the local-only slice boundary.
- Create: `docs/lyra-ds-study-slice/selection.json` — public allowlist and concept tags, without source bytes or local hashes.
- Create: `tools/create_lyra_ds_study_slice.py` — build and standalone verify commands.
- Create: `tools/test_create_lyra_ds_study_slice.py` — behavior, security, determinism, and publication tests.
- Create: `docs/lyra-ds-study-slice/README.md` — original reading path, limitations, and recovery instructions.
- Local-only generated: `local/lyra-ds-study-slice/source/**`, `MANIFEST.json`, `STUDY_MAP.md`, `LICENSE-NOTICE.md`.
- Delete after validation: `LyraStarterGame/`.

---

### Task 1: Define the exact source-selection contract

**Files:**
- Modify: `.gitignore`
- Create: `docs/lyra-ds-study-slice/selection.json`
- Test: `tools/test_create_lyra_ds_study_slice.py`

**Interfaces:**
- Consumes: source-relative paths rooted at `Samples/Games/Lyra/`.
- Produces: schema `lyra-ds-study-slice-selection/v1` with `source_commit`, `source_subdir`, `max_bytes`, `required_concepts`, and `files[{path, concepts}]`.

- [ ] **Step 1: Write selection-contract tests**

Create `tools/test_create_lyra_ds_study_slice.py` with temporary-fixture helpers and these assertions:

```python
class SelectionContractTests(unittest.TestCase):
    def test_repository_selection_has_exact_identity_and_required_groups(self):
        selection = MODULE.load_selection(ROOT / "docs/lyra-ds-study-slice/selection.json")
        self.assertEqual(selection["schema"], "lyra-ds-study-slice-selection/v1")
        self.assertEqual(selection["source_commit"], "6673776aad735f49a5ce3bbed474ffcc701e7a8e")
        self.assertEqual(selection["source_subdir"], "Samples/Games/Lyra")
        self.assertEqual(selection["max_bytes"], 10 * 1024 * 1024)
        self.assertEqual(
            set(selection["required_concepts"]),
            {"build-target", "authority-lifecycle", "ownership-player-state",
             "replication", "sessions-control-plane", "network-configuration"},
        )
        self.assertEqual(len(selection["files"]), 61)

    def test_repository_selection_paths_are_unique_relative_and_allowlisted(self):
        selection = MODULE.load_selection(ROOT / "docs/lyra-ds-study-slice/selection.json")
        issues = MODULE.validate_selection(selection)
        self.assertEqual(issues, [])
```

- [ ] **Step 2: Run the tests to verify RED**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest \
  tools.test_create_lyra_ds_study_slice.SelectionContractTests -v
```

Expected: FAIL because the module and selection file do not exist.

- [ ] **Step 3: Add the local publication boundary**

Append to `.gitignore`:

```gitignore
# EULA-governed local study slices; tracked manifests and docs live under docs/.
/local/
```

- [ ] **Step 4: Create the exact 61-file allowlist**

Create `docs/lyra-ds-study-slice/selection.json` using this schema and exact paths. Assign every file one or more of the six required concept tags.

```json
{
  "schema": "lyra-ds-study-slice-selection/v1",
  "source_commit": "6673776aad735f49a5ce3bbed474ffcc701e7a8e",
  "source_subdir": "Samples/Games/Lyra",
  "max_bytes": 10485760,
  "required_concepts": [
    "build-target",
    "authority-lifecycle",
    "ownership-player-state",
    "replication",
    "sessions-control-plane",
    "network-configuration"
  ],
  "files": [
    {"path": "Lyra.uproject", "concepts": ["build-target", "network-configuration"]},
    {"path": "Source/LyraGame.Target.cs", "concepts": ["build-target"]},
    {"path": "Source/LyraServer.Target.cs", "concepts": ["build-target"]},
    {"path": "Source/LyraGame/LyraGame.Build.cs", "concepts": ["build-target"]},

    {"path": "Source/LyraGame/GameModes/LyraGameMode.h", "concepts": ["authority-lifecycle", "sessions-control-plane"]},
    {"path": "Source/LyraGame/GameModes/LyraGameMode.cpp", "concepts": ["authority-lifecycle", "sessions-control-plane"]},
    {"path": "Source/LyraGame/GameModes/LyraGameState.h", "concepts": ["authority-lifecycle", "replication"]},
    {"path": "Source/LyraGame/GameModes/LyraGameState.cpp", "concepts": ["authority-lifecycle", "replication"]},
    {"path": "Source/LyraGame/GameModes/LyraWorldSettings.h", "concepts": ["authority-lifecycle"]},
    {"path": "Source/LyraGame/GameModes/LyraWorldSettings.cpp", "concepts": ["authority-lifecycle"]},
    {"path": "Source/LyraGame/GameModes/LyraExperienceDefinition.h", "concepts": ["authority-lifecycle"]},
    {"path": "Source/LyraGame/GameModes/LyraExperienceDefinition.cpp", "concepts": ["authority-lifecycle"]},
    {"path": "Source/LyraGame/GameModes/LyraExperienceActionSet.h", "concepts": ["authority-lifecycle"]},
    {"path": "Source/LyraGame/GameModes/LyraExperienceActionSet.cpp", "concepts": ["authority-lifecycle"]},
    {"path": "Source/LyraGame/GameModes/LyraExperienceManager.h", "concepts": ["authority-lifecycle"]},
    {"path": "Source/LyraGame/GameModes/LyraExperienceManager.cpp", "concepts": ["authority-lifecycle"]},
    {"path": "Source/LyraGame/GameModes/LyraExperienceManagerComponent.h", "concepts": ["authority-lifecycle", "replication"]},
    {"path": "Source/LyraGame/GameModes/LyraExperienceManagerComponent.cpp", "concepts": ["authority-lifecycle", "replication"]},
    {"path": "Source/LyraGame/GameModes/LyraUserFacingExperienceDefinition.h", "concepts": ["authority-lifecycle", "sessions-control-plane"]},
    {"path": "Source/LyraGame/GameModes/LyraUserFacingExperienceDefinition.cpp", "concepts": ["authority-lifecycle", "sessions-control-plane"]},
    {"path": "Source/LyraGame/System/LyraAssetManager.h", "concepts": ["authority-lifecycle"]},
    {"path": "Source/LyraGame/System/LyraAssetManager.cpp", "concepts": ["authority-lifecycle"]},
    {"path": "Source/LyraGame/System/LyraGameSession.h", "concepts": ["authority-lifecycle", "sessions-control-plane"]},
    {"path": "Source/LyraGame/System/LyraGameSession.cpp", "concepts": ["authority-lifecycle", "sessions-control-plane"]},

    {"path": "Source/LyraGame/Player/LyraPlayerSpawningManagerComponent.h", "concepts": ["authority-lifecycle", "ownership-player-state"]},
    {"path": "Source/LyraGame/Player/LyraPlayerSpawningManagerComponent.cpp", "concepts": ["authority-lifecycle", "ownership-player-state"]},
    {"path": "Source/LyraGame/Player/LyraPlayerStart.h", "concepts": ["authority-lifecycle", "ownership-player-state"]},
    {"path": "Source/LyraGame/Player/LyraPlayerStart.cpp", "concepts": ["authority-lifecycle", "ownership-player-state"]},
    {"path": "Source/LyraGame/Player/LyraPlayerController.h", "concepts": ["ownership-player-state", "replication"]},
    {"path": "Source/LyraGame/Player/LyraPlayerController.cpp", "concepts": ["ownership-player-state", "replication"]},
    {"path": "Source/LyraGame/Player/LyraPlayerState.h", "concepts": ["ownership-player-state", "replication"]},
    {"path": "Source/LyraGame/Player/LyraPlayerState.cpp", "concepts": ["ownership-player-state", "replication"]},

    {"path": "Source/LyraGame/System/LyraReplicationGraph.h", "concepts": ["replication"]},
    {"path": "Source/LyraGame/System/LyraReplicationGraph.cpp", "concepts": ["replication"]},
    {"path": "Source/LyraGame/System/LyraReplicationGraphSettings.h", "concepts": ["replication", "network-configuration"]},
    {"path": "Source/LyraGame/System/LyraReplicationGraphSettings.cpp", "concepts": ["replication", "network-configuration"]},
    {"path": "Source/LyraGame/System/LyraReplicationGraphTypes.h", "concepts": ["replication"]},
    {"path": "Source/LyraGame/Messages/LyraVerbMessage.h", "concepts": ["replication"]},
    {"path": "Source/LyraGame/Messages/LyraVerbMessageReplication.h", "concepts": ["replication"]},
    {"path": "Source/LyraGame/Messages/LyraVerbMessageReplication.cpp", "concepts": ["replication"]},

    {"path": "Plugins/CommonUser/CommonUser.uplugin", "concepts": ["sessions-control-plane"]},
    {"path": "Plugins/CommonUser/Source/CommonUser/CommonUser.Build.cs", "concepts": ["sessions-control-plane"]},
    {"path": "Plugins/CommonUser/Source/CommonUser/Public/CommonSessionSubsystem.h", "concepts": ["sessions-control-plane"]},
    {"path": "Plugins/CommonUser/Source/CommonUser/Private/CommonSessionSubsystem.cpp", "concepts": ["sessions-control-plane"]},
    {"path": "Plugins/CommonUser/Source/CommonUser/Public/CommonUserTypes.h", "concepts": ["sessions-control-plane"]},
    {"path": "Plugins/CommonUser/Source/CommonUser/Private/CommonUserTypes.cpp", "concepts": ["sessions-control-plane"]},
    {"path": "Plugins/CommonUser/Source/CommonUser/Public/CommonUserSubsystem.h", "concepts": ["sessions-control-plane"]},
    {"path": "Plugins/CommonUser/Source/CommonUser/Private/CommonUserSubsystem.cpp", "concepts": ["sessions-control-plane"]},
    {"path": "Plugins/CommonUser/Source/CommonUser/Public/CommonUserModule.h", "concepts": ["sessions-control-plane"]},
    {"path": "Plugins/CommonUser/Source/CommonUser/Private/CommonUserModule.cpp", "concepts": ["sessions-control-plane"]},

    {"path": "Plugins/ModularGameplayActors/Source/ModularGameplayActors/ModularGameplayActors.Build.cs", "concepts": ["authority-lifecycle"]},
    {"path": "Plugins/ModularGameplayActors/Source/ModularGameplayActors/Public/ModularGameMode.h", "concepts": ["authority-lifecycle"]},
    {"path": "Plugins/ModularGameplayActors/Source/ModularGameplayActors/Private/ModularGameMode.cpp", "concepts": ["authority-lifecycle"]},
    {"path": "Plugins/ModularGameplayActors/Source/ModularGameplayActors/Public/ModularGameState.h", "concepts": ["authority-lifecycle", "replication"]},
    {"path": "Plugins/ModularGameplayActors/Source/ModularGameplayActors/Private/ModularGameState.cpp", "concepts": ["authority-lifecycle", "replication"]},
    {"path": "Plugins/ModularGameplayActors/Source/ModularGameplayActors/Public/ModularPlayerController.h", "concepts": ["ownership-player-state"]},
    {"path": "Plugins/ModularGameplayActors/Source/ModularGameplayActors/Private/ModularPlayerController.cpp", "concepts": ["ownership-player-state"]},
    {"path": "Plugins/ModularGameplayActors/Source/ModularGameplayActors/Public/ModularPlayerState.h", "concepts": ["ownership-player-state", "replication"]},
    {"path": "Plugins/ModularGameplayActors/Source/ModularGameplayActors/Private/ModularPlayerState.cpp", "concepts": ["ownership-player-state", "replication"]},

    {"path": "Config/DefaultEngine.ini", "concepts": ["network-configuration", "sessions-control-plane", "replication"]},
    {"path": "Config/DefaultGame.ini", "concepts": ["network-configuration", "replication"]}
  ]
}
```

- [ ] **Step 5: Implement minimal selection validation**

Create `tools/create_lyra_ds_study_slice.py` with:

```python
ALLOWED_SUFFIXES = {".h", ".cpp", ".cs", ".ini", ".uproject", ".uplugin"}
FORBIDDEN_PARTS = {".git", "Binaries", "Build", "Content", "DerivedDataCache", "Intermediate", "Saved"}
REQUIRED_CONCEPTS = {
    "build-target", "authority-lifecycle", "ownership-player-state",
    "replication", "sessions-control-plane", "network-configuration",
}

def load_selection(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))

def validate_selection(selection: dict) -> list[str]:
    issues: list[str] = []
    paths: set[str] = set()
    represented: set[str] = set()
    if selection.get("schema") != "lyra-ds-study-slice-selection/v1":
        issues.append("unsupported selection schema")
    if selection.get("required_concepts") and set(selection["required_concepts"]) != REQUIRED_CONCEPTS:
        issues.append("required concept set mismatch")
    for record in selection.get("files", []):
        raw = record.get("path", "")
        path = PurePosixPath(raw)
        if not raw or path.is_absolute() or ".." in path.parts:
            issues.append(f"unsafe relative path: {raw}")
            continue
        if raw in paths:
            issues.append(f"duplicate source path: {raw}")
        paths.add(raw)
        if set(path.parts) & FORBIDDEN_PARTS:
            issues.append(f"forbidden path component: {raw}")
        if path.suffix not in ALLOWED_SUFFIXES:
            issues.append(f"forbidden source suffix: {raw}")
        concepts = set(record.get("concepts", []))
        if not concepts or not concepts <= REQUIRED_CONCEPTS:
            issues.append(f"invalid concept tags: {raw}")
        represented |= concepts
    if represented != REQUIRED_CONCEPTS:
        issues.append("selection does not cover every required concept")
    return issues
```

- [ ] **Step 6: Run contract tests to verify GREEN**

Run the Task 1 test command. Expected: two tests PASS.

- [ ] **Step 7: Commit the selection contract**

```bash
git add .gitignore docs/lyra-ds-study-slice/selection.json \
  tools/create_lyra_ds_study_slice.py tools/test_create_lyra_ds_study_slice.py
git commit -m "feat: define Lyra DS study slice"
```

---

### Task 2: Build and independently verify the local slice

**Files:**
- Modify: `tools/create_lyra_ds_study_slice.py`
- Modify: `tools/test_create_lyra_ds_study_slice.py`
- Create: `docs/lyra-ds-study-slice/README.md`

**Interfaces:**
- Consumes: `build_slice(source_checkout: Path, destination: Path, selection: dict) -> dict`.
- Produces: local manifest schema `lyra-ds-study-slice-manifest/v1` and `verify_slice(destination: Path) -> list[str]`.

- [ ] **Step 1: Write RED tests for exact copying and standalone verification**

Add tests using a temporary fake checkout:

```python
def test_build_copies_exact_bytes_and_emits_deterministic_manifest(self):
    source, selection = self.fixture_checkout()
    destination = self.root / "slice"
    first = MODULE.build_slice(source, destination, selection)
    first_bytes = (destination / "MANIFEST.json").read_bytes()
    second = MODULE.build_slice(source, destination, selection)
    self.assertEqual(first, second)
    self.assertEqual(first_bytes, (destination / "MANIFEST.json").read_bytes())
    self.assertEqual(MODULE.verify_slice(destination), [])

def test_verify_detects_tampered_source_bytes(self):
    source, selection = self.fixture_checkout()
    destination = self.root / "slice"
    MODULE.build_slice(source, destination, selection)
    copied = next((destination / "source").rglob("*.cpp"))
    copied.write_text("tampered", encoding="utf-8")
    self.assertIn("hash mismatch", "\n".join(MODULE.verify_slice(destination)))

def test_verify_rejects_manifest_path_escape(self):
    source, selection = self.fixture_checkout()
    destination = self.root / "slice"
    MODULE.build_slice(source, destination, selection)
    manifest_path = destination / "MANIFEST.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["records"][0]["slice_path"] = "../outside.cpp"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    self.assertIn("unsafe manifest path", "\n".join(MODULE.verify_slice(destination)))

def test_build_rejects_missing_source_oversize_secret_and_unowned_destination(self):
    source, selection = self.fixture_checkout("missing")
    selected = source / selection["source_subdir"] / selection["files"][0]["path"]
    selected.unlink()
    with self.assertRaisesRegex(RuntimeError, "missing selected source"):
        MODULE.build_slice(source, self.root / "missing-slice", selection)

    source, selection = self.fixture_checkout("oversize")
    selection["max_bytes"] = 0
    with self.assertRaisesRegex(RuntimeError, "slice exceeds 0 bytes"):
        MODULE.build_slice(source, self.root / "oversize-slice", selection)

    source, selection = self.fixture_checkout("secret")
    selected = source / selection["source_subdir"] / selection["files"][0]["path"]
    selected.write_bytes(b"client_secret = do-not-copy")
    with self.assertRaisesRegex(RuntimeError, "credential-like content"):
        MODULE.build_slice(source, self.root / "secret-slice", selection)

    source, selection = self.fixture_checkout("destination")
    destination = self.root / "unowned-slice"
    destination.mkdir()
    with self.assertRaisesRegex(RuntimeError, "destination is not a generated Lyra slice"):
        MODULE.build_slice(source, destination, selection)

    source, selection = self.fixture_checkout("temp")
    destination = self.root / "temp-slice"
    destination.with_name(destination.name + ".tmp").mkdir()
    with self.assertRaisesRegex(RuntimeError, "refusing to replace unowned path"):
        MODULE.build_slice(source, destination, selection)
```

- [ ] **Step 2: Run tests to verify RED**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest \
  tools.test_create_lyra_ds_study_slice -v
```

Expected: the build/verify tests FAIL because the functions do not exist.

- [ ] **Step 3: Implement build, manifest, study-map, and license generation**

Implement these exact behaviors:

```python
MANIFEST_SCHEMA = "lyra-ds-study-slice-manifest/v1"
OWNER_MARKER = ".generated-lyra-ds-study-slice"
SECRET_RE = re.compile(
    rb"(?i)(client[_-]?secret|private[_-]?key|password\s*=|access[_-]?token)"
)

def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def build_slice(source_checkout: Path, destination: Path, selection: dict) -> dict:
    issues = validate_selection(selection)
    if issues:
        raise RuntimeError("; ".join(issues))
    source_root = (source_checkout / selection["source_subdir"]).resolve()
    if destination.resolve() == source_checkout.resolve() or source_checkout.resolve() in destination.resolve().parents:
        raise RuntimeError("destination must not be inside source checkout")
    if destination.exists() and not (destination / OWNER_MARKER).is_file():
        raise RuntimeError("destination is not a generated Lyra slice")

    temp = destination.with_name(destination.name + ".tmp")
    backup = destination.with_name(destination.name + ".previous")
    for generated in (temp, backup):
        if generated.exists():
            if not (generated / OWNER_MARKER).is_file():
                raise RuntimeError(f"refusing to replace unowned path: {generated}")
            shutil.rmtree(generated)
    (temp / "source").mkdir(parents=True)
    (temp / OWNER_MARKER).write_text(MANIFEST_SCHEMA + "\n", encoding="utf-8")
    records = []
    total = 0
    for selected in selection["files"]:
        relative = PurePosixPath(selected["path"])
        source = source_root.joinpath(*relative.parts)
        resolved_source = source.resolve()
        if source_root not in resolved_source.parents or not source.is_file() or source.is_symlink():
            raise RuntimeError(f"missing selected source: {relative}")
        data = source.read_bytes()
        if SECRET_RE.search(data):
            raise RuntimeError(f"credential-like content: {relative}")
        total += len(data)
        if total > selection["max_bytes"]:
            raise RuntimeError(f"slice exceeds {selection['max_bytes']} bytes")
        target = temp / "source" / Path(*relative.parts)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        records.append({
            "source_path": relative.as_posix(),
            "slice_path": f"source/{relative.as_posix()}",
            "sha256": sha256_bytes(data),
            "bytes": len(data),
            "concepts": sorted(selected["concepts"]),
        })

    manifest = {
        "schema": MANIFEST_SCHEMA,
        "source_remote": "https://github.com/EpicGames/UnrealEngine.git",
        "source_commit": selection["source_commit"],
        "source_subdir": selection["source_subdir"],
        "total_bytes": total,
        "records": records,
    }
    (temp / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (temp / "STUDY_MAP.md").write_text(render_study_map(manifest), encoding="utf-8")
    (temp / "LICENSE-NOTICE.md").write_text(render_license_notice(manifest), encoding="utf-8")
    (temp / OWNER_MARKER).write_text(MANIFEST_SCHEMA + "\n", encoding="utf-8")
    if destination.exists():
        destination.replace(backup)
    try:
        temp.replace(destination)
    except BaseException:
        if backup.exists() and not destination.exists():
            backup.replace(destination)
        raise
    if backup.exists():
        shutil.rmtree(backup)
    return manifest
```

`render_study_map()` must emit the seven-step reading trace from the design and list paths grouped by concept. `render_license_notice()` must link to the Unreal EULA, state the exact remote/commit, state that the slice is local-only, and state that it cannot build independently.

- [ ] **Step 4: Implement standalone verification and CLI**

```python
def verify_slice(destination: Path) -> list[str]:
    issues: list[str] = []
    manifest_path = destination / "MANIFEST.json"
    if not manifest_path.is_file() or not (destination / OWNER_MARKER).is_file():
        return ["not a generated Lyra DS study slice"]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("schema") != MANIFEST_SCHEMA:
        issues.append("unsupported manifest schema")
    seen: set[str] = set()
    total = 0
    for record in manifest.get("records", []):
        relative = record.get("slice_path", "")
        relative_path = PurePosixPath(relative)
        if (
            not relative
            or relative_path.is_absolute()
            or ".." in relative_path.parts
            or not relative_path.parts
            or relative_path.parts[0] != "source"
        ):
            issues.append(f"unsafe manifest path: {relative}")
            continue
        if relative in seen:
            issues.append(f"duplicate slice path: {relative}")
            continue
        seen.add(relative)
        path = destination / relative
        if not path.is_file() or path.is_symlink():
            issues.append(f"missing slice file: {relative}")
            continue
        data = path.read_bytes()
        total += len(data)
        if sha256_bytes(data) != record.get("sha256"):
            issues.append(f"hash mismatch: {relative}")
    if total != manifest.get("total_bytes"):
        issues.append("total byte count mismatch")
    return issues
```

CLI:

```text
python3 tools/create_lyra_ds_study_slice.py build \
  --source-checkout LyraStarterGame \
  --destination local/lyra-ds-study-slice \
  --selection docs/lyra-ds-study-slice/selection.json

python3 tools/create_lyra_ds_study_slice.py verify \
  --destination local/lyra-ds-study-slice
```

Exit 0 on success; exit 2 with issues on validation failure.

- [ ] **Step 5: Write tracked README**

Create `docs/lyra-ds-study-slice/README.md` with:

- EULA/local-only warning;
- non-runnable limitation;
- seven-step reading order;
- links to the existing UE 5.8 wiki articles;
- exact build/verify commands;
- remote, commit, and Epic-authentication recovery instructions;
- explicit statement that `local/` must never be staged.

- [ ] **Step 6: Run Task 2 tests and publication scan**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tools.test_create_lyra_ds_study_slice -v
git check-ignore local/lyra-ds-study-slice/source/example.cpp
git grep -n 'LyraStarterGame/Samples/Games/Lyra/Source' -- ':!docs/lyra-ds-study-slice/selection.json' ':!docs/superpowers/**'
```

Expected: all slice tests PASS; `git check-ignore` identifies `/local/`; the grep output contains only original documentation/tool strings, never copied source bodies.

- [ ] **Step 7: Commit the generator and documentation**

```bash
git add tools/create_lyra_ds_study_slice.py tools/test_create_lyra_ds_study_slice.py \
  docs/lyra-ds-study-slice/README.md
git commit -m "feat: build local Lyra DS study slice"
```

---

### Task 3: Generate, independently audit, and preserve the slice

**Files:**
- Local-only create: `local/lyra-ds-study-slice/**`
- Read-only source: `LyraStarterGame/**`

**Interfaces:**
- Consumes: Task 2 `build` and `verify` CLI.
- Produces: a standalone verified slice that no longer depends on `LyraStarterGame`.

- [ ] **Step 1: Verify source identity and cleanliness**

Run:

```bash
test "$(git -C LyraStarterGame rev-parse HEAD)" = \
  6673776aad735f49a5ce3bbed474ffcc701e7a8e
test -z "$(git -C LyraStarterGame status --porcelain --untracked-files=no)"
```

Expected: both commands exit 0.

- [ ] **Step 2: Build the local slice**

Run the Task 2 `build` command. Expected: `PASS: 61 files, <10485760 bytes`.

- [ ] **Step 3: Verify deterministic regeneration**

Hash `MANIFEST.json`, rebuild, hash it again, and require exact equality:

```bash
before=$(shasum -a 256 local/lyra-ds-study-slice/MANIFEST.json | awk '{print $1}')
python3 tools/create_lyra_ds_study_slice.py build --source-checkout LyraStarterGame \
  --destination local/lyra-ds-study-slice \
  --selection docs/lyra-ds-study-slice/selection.json
after=$(shasum -a 256 local/lyra-ds-study-slice/MANIFEST.json | awk '{print $1}')
test "$before" = "$after"
```

- [ ] **Step 4: Run an independent source-to-slice audit**

For every selection record, independently compare source and destination bytes
with `cmp`, and independently compare `shasum -a 256` to the local manifest.
Expected: 61/61 byte identities and 61/61 hash identities.

- [ ] **Step 5: Confirm publication isolation**

Run:

```bash
git status --short --ignored local/
git ls-files local/
git diff --cached --name-only | rg '^(local/|LyraStarterGame/)' && exit 1 || true
```

Expected: local slice is ignored; `git ls-files` prints nothing; no staged source exists.

- [ ] **Step 6: Record the pre-deletion size and free space**

Run `du -sh LyraStarterGame local/lyra-ds-study-slice` and `df -h /System/Volumes/Data` and retain the output in the implementation report.

---

### Task 4: Delete the full checkout and prove post-deletion integrity

**Files:**
- Delete: `LyraStarterGame/`
- Preserve: `local/lyra-ds-study-slice/**`

**Interfaces:**
- Consumes: independently verified Task 3 slice.
- Produces: reclaimed disk space and a standalone verified reading slice.

- [ ] **Step 1: Re-run the final deletion gate**

Run the standalone verifier, require exactly 61 records, require slice size at
most 10 MiB, require the source checkout exists, and require no path under
`local/` is tracked. Abort deletion on any failure.

- [ ] **Step 2: Remove the authorized checkout**

Run from the repository root:

```bash
rm -rf -- LyraStarterGame
```

This destructive command is authorized by the approved design and must not be
generalized to any other path.

- [ ] **Step 3: Verify deletion and standalone slice**

Run:

```bash
test ! -e LyraStarterGame
python3 tools/create_lyra_ds_study_slice.py verify \
  --destination local/lyra-ds-study-slice
```

Expected: checkout absent and verifier PASS with 61 records.

- [ ] **Step 4: Verify reclaimed space**

Run `df -g /System/Volumes/Data`. Expected: more than 40 GiB available. Record
the actual reclaimed amount relative to Task 3.

- [ ] **Step 5: Run the complete repository verification**

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tools -p 'test*.py'
PYTHONDONTWRITEBYTECODE=1 python3 tools/verify_ue58_wiki.py --root .
git diff --check
git status --short --untracked-files=no
```

Expected: the 195-test baseline plus all new slice tests PASS; UE verifier reports
`PASS (36 ingested sources, 9 categories, 7 articles)`; tracked tree is clean
apart from intended task changes.

- [ ] **Step 6: Commit any final tracked report correction**

Only if exact measured values require updating the original README, modify the
README with those values, rerun Task 4 verification, and commit:

```bash
git add docs/lyra-ds-study-slice/README.md
git commit -m "docs: record Lyra slice verification"
```

Never stage `local/` or a recreated `LyraStarterGame/` path.

---

### Task 5: Final review, integration, and publication

**Files:**
- Review all tracked changes from the plan base to feature HEAD.
- Do not add local source files.

**Interfaces:**
- Consumes: verified feature branch and local slice.
- Produces: fast-forwarded and pushed `codex/games-series-course`.

- [ ] **Step 1: Run final requirement audit**

Confirm every acceptance criterion in the design with fresh commands. Confirm
that the tracked diff contains only `.gitignore`, original docs/selection,
Python tool/tests, design, and plan.

- [ ] **Step 2: Run final security/publication scan**

Reject absolute home paths, access tokens, passwords, private keys, copied Epic
source bodies, `local/`, and `LyraStarterGame/` from the tracked diff.

- [ ] **Step 3: Run final tests from feature HEAD**

Run the complete Task 4 test and verifier commands again and require zero
failures.

- [ ] **Step 4: Integrate locally**

Fast-forward the reviewed feature branch into `codex/games-series-course`, then
rerun the standalone slice verifier and full tests from the main worktree.

- [ ] **Step 5: Push and confirm remote head**

Push `codex/games-series-course` to `origin`, compare `git ls-remote` with local
HEAD, clean up the owned worktree/feature branch, and leave unrelated untracked
course work untouched.
