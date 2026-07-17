# Lyra Dedicated-Server Study Slice Design

**Date:** 2026-07-18

**Status:** Draft for written-spec review

**Repository:** `t04dJ14n9/games_series_course`

**Source checkout:** `LyraStarterGame` at Epic Unreal Engine commit
`6673776aad735f49a5ce3bbed474ffcc701e7a8e`

## Objective

Replace the 103.9 GiB Unreal Engine/Lyra checkout with a small, read-only source
slice that is sufficient to study dedicated-server architecture. The slice is
for code reading, not compilation or execution. The existing UE 5.8 wiki remains
the conceptual guide; the slice supplies representative Lyra implementation
evidence.

The operation must reclaim the full checkout's disk space without losing the
ability to trace these concepts:

- server build targets and server-only target intent;
- authoritative game lifecycle through GameMode, GameState, and GameSession;
- experience selection and loading;
- player ownership through PlayerController and PlayerState;
- replicated state, RPC/prediction examples, and Replication Graph routing;
- Common User/session orchestration as a control-plane concern;
- the networking configuration that selects drivers or replication behavior.

## Constraints

- Epic source remains governed by the Unreal Engine EULA.
- No copied Epic Engine or Lyra source is committed or pushed to the public
  repository.
- The retained source must be exact bytes from the approved checkout; teaching
  commentary lives in separately authored documentation.
- The slice is explicitly non-runnable and non-buildable without an authorized
  Unreal Engine checkout.
- No binaries, cooked content, assets, generated project files, build products,
  caches, Git objects, credentials, private platform identifiers, or editor-only
  material may enter the slice.
- Deletion happens only after the slice, manifest, and required-concept checks
  pass.
- The operation preserves all unrelated untracked course work.

## Options Considered

### 1. Curated read-only DS slice — selected

Keep an explicit allowlist of roughly 40–70 source/configuration files plus
local study metadata. This gives the shortest useful reading path and reclaims
almost all 103.9 GiB.

### 2. Entire Lyra source/configuration tree

The complete Lyra `Source` tree is only about 2.8 MiB, with relevant plugin
source adding less than 1 MiB. This is compact but includes hundreds of files
unrelated to dedicated-server learning and obscures the architecture.

### 3. Runnable minimal server project

Keeping a buildable project requires a compatible Unreal Engine checkout,
generated data, and platform toolchains. It would retain tens of gigabytes and
conflicts with the disk-recovery goal.

## Storage Layout

The copied source lives only at:

`local/lyra-ds-study-slice/`

`/local/` is Git-ignored. The local slice contains:

- `source/` — exact copied files preserving paths relative to
  `Samples/Games/Lyra/`;
- `STUDY_MAP.md` — local reading order and backend-to-game-server analogies;
- `MANIFEST.json` — source commit, source-relative path, destination-relative
  path, SHA-256, byte size, and concept tags for every copied file;
- `LICENSE-NOTICE.md` — the checkout's EULA notice and a statement that the
  slice is local-only and non-runnable.

Tracked, original material lives at:

- `docs/lyra-ds-study-slice/README.md` — purpose, architecture reading order,
  limitations, and recovery instructions;
- `docs/lyra-ds-study-slice/selection.json` — the explicit source-relative
  allowlist and concept tags, but no Epic source content or hashes derived from
  private user state;
- `tools/create_lyra_ds_study_slice.py` — deterministic copy/verify command.

The tool accepts source and destination roots explicitly. It refuses to copy
from the destination, refuses paths outside the source checkout, writes to a
temporary sibling directory, verifies it, and atomically replaces only a
previous generated slice.

## Selection Boundary

The implementation plan will enumerate the exact allowlist. It is bounded by
the following groups.

### Build and project identity

- `Lyra.uproject`;
- `LyraServer.Target.cs`;
- `LyraGame.Target.cs`;
- `LyraGame.Build.cs`.

These show the distinction between a game module and a server target without
retaining UnrealBuildTool or Engine source.

### Authority and match lifecycle

- Lyra GameMode, GameState, GameSession, and WorldSettings declarations and
  implementations;
- Experience Definition, Action Set, Manager, and Manager Component files that
  participate in server-side experience loading;
- only directly necessary helper declarations required to make that reading
  path intelligible.

### Connection ownership and player state

- Lyra PlayerController and PlayerState declarations and implementations;
- the minimal pawn/control helpers needed to understand authoritative spawn and
  possession, if direct references otherwise make the trace incomplete.

### Replication and messages

- Lyra Replication Graph, settings, and types;
- replicated verb-message declarations and implementations;
- a minimal representative ability or gameplay path only when it demonstrates
  prediction, server validation, authoritative mutation, or correction more
  clearly than the core files.

### Sessions and control plane

- Common Session Subsystem public/private implementation;
- the minimum Common User type/module declarations required to interpret its
  API;
- no online credentials, developer portal values, or platform secrets.

### Configuration

Only complete source configuration files that pass the publication-safety scan
and show net-driver, Replication Graph, Iris/legacy selection, server travel, or
online-service selection are copied. Configuration containing credentials or
private identifiers is excluded rather than sanitized into an allegedly exact
source record.

## Study Map

The local study map teaches one end-to-end trace:

1. `LyraServer.Target.cs` selects the server build target.
2. GameMode chooses the experience and owns server-only rules.
3. Experience Manager loads the experience and game-feature actions.
4. GameState exposes replicated match/experience state.
5. PlayerController and PlayerState establish connection ownership and
   per-player replicated state.
6. Replication Graph or the configured replication system decides who receives
   actor state.
7. Common Session coordinates identity/session discovery before clients use UE
   gameplay networking.

Each step records the exact source paths and points back to the existing UE 5.8
wiki guides. The map explicitly distinguishes control-plane session metadata
from the gameplay data plane.

## Validation

Before deletion, the generator must prove:

1. every allowlisted source exists under the approved checkout;
2. every copied byte hashes identically to its source;
3. every destination is below `local/lyra-ds-study-slice/source/`;
4. the manifest has unique source paths, destination paths, and hashes;
5. no copied file matches binary, asset, generated, cache, build, credential,
   or private-key patterns;
6. required concept groups are all represented;
7. the generated slice is no more than 10 MiB;
8. a second generation is deterministic;
9. tracked documentation contains no absolute home path or copied Epic source.

The source checkout is deleted only after two independently computed manifests
agree. After deletion:

- `LyraStarterGame` must not exist;
- the local slice must still pass its standalone manifest verifier;
- free space must exceed the repository's 40 GiB safety floor;
- all 195 repository tool tests are rerun;
- the UE 5.8 verifier must still report a passing 36-source, nine-category,
  seven-article corpus.

## Deletion and Recovery

Deletion removes the entire ignored `LyraStarterGame/` directory, including its
58.4 GiB Engine tree, 23.5 GiB nested Git database, 20.9 GiB Samples tree, build
outputs, and generated state. The user explicitly authorized this destructive
operation after the local slice is verified.

Recovery does not depend on the deleted nested Git database. The tracked README
records:

- remote: `https://github.com/EpicGames/UnrealEngine.git`;
- commit: `6673776aad735f49a5ce3bbed474ffcc701e7a8e`;
- the authenticated Epic/Unreal source-access prerequisite;
- the generator command needed to recreate the local slice from a future
  authorized checkout.

## Git and Publication

Only original tooling, selection metadata, documentation, tests, and the
`/local/` ignore rule are committed. The Epic source slice, its per-file hashes,
and the original checkout remain local. Publication checks must reject any file
under `local/` or copied Epic source path from the staged diff.

The implementation is performed on a dedicated `codex/` branch, reviewed, then
fast-forwarded into `codex/games-series-course` and pushed after verification.

## Acceptance Criteria

- A deterministic local slice exists and is at most 10 MiB.
- The slice covers every required dedicated-server concept group.
- The slice verifies without access to the deleted checkout.
- No Epic source is tracked or pushed.
- The 103.9 GiB `LyraStarterGame` checkout is removed.
- Free space is above 40 GiB.
- All relevant and repository-wide tests pass after deletion.
- The tracked README provides a coherent reading order and recovery path.
- Unrelated local course assets remain untouched.
