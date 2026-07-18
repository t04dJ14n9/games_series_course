# Lyra Dedicated-Server Study Slice

This repository can generate a small, local-only code-reading slice from an
authorized Epic Unreal Engine checkout. The slice preserves representative
Lyra dedicated-server code without retaining the full Engine, binary outputs,
content assets, generated projects, or nested Git history.

## License and Publication Boundary

The copied files remain governed by the
[Unreal Engine End User License Agreement](https://www.unrealengine.com/eula).
They are local-only and must not be committed or redistributed from this public
repository.

The actual source slice is written under `local/lyra-ds-study-slice/`, which is
Git-ignored. Only this original guide, the public path selection, generator, and
tests are tracked. The local hash manifest is also ignored because it describes
the user's EULA-governed source copy.

## Limitations

The slice is deliberately non-runnable and non-buildable. It omits Unreal
Engine source, generated headers, modules unrelated to the reading path,
content assets, maps, binaries, and toolchains. It is evidence for studying
architecture, not a replacement for an authorized Unreal installation or the
Lyra sample.

Source provenance:

- Remote: `https://github.com/EpicGames/UnrealEngine.git`
- Commit: `6673776aad735f49a5ce3bbed474ffcc701e7a8e`
- Source root: `Samples/Games/Lyra/`

## Seven-Step Reading Order

1. **Build target:** Begin with `Source/LyraServer.Target.cs`, then compare it
   with `Source/LyraGame.Target.cs` and `Source/LyraGame/LyraGame.Build.cs`.
   This is the build-time distinction between server and general game targets.
2. **Authoritative rules:** Read `LyraGameMode` and `LyraWorldSettings`.
   GameMode exists on the authority and selects the experience that defines the
   match; it is not replicated to clients.
3. **Experience loading:** Follow `LyraExperienceDefinition`,
   `LyraExperienceActionSet`, `LyraExperienceManager`, and
   `LyraExperienceManagerComponent`. This connects asset selection to runtime
   game-feature activation.
4. **Replicated match state:** Read `LyraGameState` and `LyraGameSession`.
   Compare server-only policy with state that clients eventually observe.
5. **Connection ownership:** Trace `LyraPlayerController`, `LyraPlayerState`,
   `LyraPlayerSpawningManagerComponent`, and `LyraPlayerStart`. This is the
   ownership, spawn, possession, and per-player replication path.
6. **Replication routing:** Read `LyraReplicationGraph`, its settings/types,
   and the replicated verb-message files. Treat Replication Graph and Iris as
   alternative replication paths selected by configuration, not a combined
   stack for one net driver.
7. **Session control plane:** Finish with `CommonSessionSubsystem` and the
   minimum Common User types/subsystem. Session discovery and identity are the
   control plane; authoritative UE actor replication is the gameplay data
   plane.

Use these wiki guides alongside the code:

- [UE 5.8 Dedicated-Server Handbook](../../wiki/unreal-engine/ue58-dedicated-server-handbook.md)
- [Build, Cook, Package, and Run](../../wiki/unreal-engine/ue58-build-cook-package-run.md)
- [Authority, Replication, RPCs, Ownership, and Movement](../../wiki/unreal-engine/ue58-authority-replication-rpcs.md)
- [Iris and Replication Graph](../../wiki/unreal-engine/ue58-iris-and-replication-graph.md)
- [Sessions, EOS, Common User, and Lyra](../../wiki/unreal-engine/ue58-sessions-eos-common-user-lyra.md)
- [Network Testing, Debugging, and Profiling](../../wiki/unreal-engine/ue58-network-testing-debugging-profiling.md)
- [Deployment, Operations, Replays, and Security](../../wiki/unreal-engine/ue58-deployment-operations-replays-security.md)

## Build the Local Slice

From the repository root, while the authorized checkout exists:

```bash
python3 tools/create_lyra_ds_study_slice.py build \
  --source-checkout LyraStarterGame \
  --destination local/lyra-ds-study-slice \
  --selection docs/lyra-ds-study-slice/selection.json
```

The generator copies exact bytes for the 61 selected files, writes a local
SHA-256 manifest, and creates `STUDY_MAP.md` plus `LICENSE-NOTICE.md`. It refuses
unsafe paths, generated/build directories, credential-like content, oversized
output, and destinations it does not own.

## Verify Without the Original Checkout

After the full checkout has been removed:

```bash
python3 tools/create_lyra_ds_study_slice.py verify \
  --destination local/lyra-ds-study-slice
```

Verification checks manifest path safety, exact hashes and byte counts, missing
or unexpected source files, metadata, and the generator ownership marker. It
does not require `LyraStarterGame/`.

## Recovery

If the local slice is lost, restore access to Epic's private Unreal Engine
GitHub repository, fetch commit
`6673776aad735f49a5ce3bbed474ffcc701e7a8e`, and run the build command above.
The public `selection.json` is the complete recovery allowlist; it contains file
paths and concept tags but no copied Epic source.

Never stage `local/` or a recreated `LyraStarterGame/` directory. Before any
push, confirm both commands print nothing:

```bash
git ls-files local
git diff --cached --name-only -- local LyraStarterGame
```
