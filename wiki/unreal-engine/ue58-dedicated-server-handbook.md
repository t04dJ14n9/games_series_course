# UE 5.8 Dedicated-Server Handbook

> Sources: Epic Games, Unreal Engine 5.8 documentation, 2026-07-17
> Raw: [Command-Line Arguments in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/command-line-arguments-in-unreal-engine.md); [Downloading Source Code in Unreal Engine. | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/downloading-source-code-in-unreal-engine.md); [Lyra Sample Game in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/lyra-sample-game-in-unreal-engine.md); [Multiplayer Programming Quick Start for Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/multiplayer-programming-quick-start-for-unreal-engine.md); [Networking Overview for Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/networking-overview-for-unreal-engine.md); [Setting Up Dedicated Servers in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/setting-up-dedicated-servers-in-unreal-engine.md); [Unreal Engine Build Tool Target Reference | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/unreal-engine-build-tool-target-reference.md)
> Updated: 2026-07-17

## Overview

This is the entry route for learning Unreal Engine 5.8 dedicated servers as a backend engineer. The smallest useful milestone is not “the binary starts.” It is a headless authority that loads the intended map and game mode, accepts two distinct clients, resolves one gameplay action on the server, exposes enough evidence to diagnose the run, and shuts down deliberately.

Unreal multiplayer uses a client-server model. Clients collect input and present local views; the server advances the authoritative game state and sends selected state back through replication. A dedicated server removes the local player and rendering workload of a listen server. That distinction improves fairness and reserves process capacity for simulation and networking, but it does not supply identity, matchmaking, persistence, fleet management, or production observability by itself.

### Sources

The evidence base is the reviewed UE 5.8 Epic documentation corpus named in the metadata above. Platform-specific examples retain their source qualification; in particular, Epic's retained Lyra dedicated-server walkthrough is a Windows and Visual Studio workflow.

### Raw

The `Raw` metadata line is the canonical, manifest-sorted source set for this article. It is provenance, not a claim that every source documents every platform lane described below.

## Backend Lens: A Match Server Is a Continuously Simulated Authority

### Backend lens

A web service often advances state at request boundaries. A match server advances a world every tick: movement, timers, collisions, abilities, and replication work continue even when no new business request arrives. Think of the process as a single-writer authority with continuously evaluated read models, not as an HTTP handler wrapped around a database.

The analogy has limits:

| Backend concept | Unreal bridge | Difference that matters |
|---|---|---|
| System of record | Authoritative server world | The world is time-stepped and mostly memory-resident during a match. |
| Command | Client input or server RPC request | Ownership and network role constrain which process can route it. |
| Materialized view | Replicated client state | Delivery is filtered by relevance, priority, dormancy, and bandwidth. |
| Control plane | Login, session, lobby, allocation, address resolution | It gets a player to the match; it is not the gameplay connection itself. |
| Durable store | External persistence | Replicated actors are not a durable player database. |

The practical consequence is to separate three questions during every incident: Did the control plane choose the right process? Did the client establish the gameplay connection? Did the authoritative simulation produce and replicate the expected result?

## Architecture Illustration

```mermaid
flowchart LR
  subgraph Clients["Player processes"]
    C1["Client A: presentation + local input"]
    C2["Client B: presentation + local input"]
  end

  subgraph External["External services"]
    ID["Identity"]
    MM["Matchmaking / session metadata"]
    DB["Durable persistence"]
  end

  CP["Session / allocation control plane"]
  S["Authoritative UE server tick"]
  R["Replication and connection routing"]
  O["Observability: logs, metrics, traces"]

  C1 -->|"control plane: login / queue"| CP
  C2 -->|"control plane: login / queue"| CP
  CP -->|"control plane: authenticate"| ID
  CP -->|"control plane: create / find match"| MM
  CP -->|"control plane: resolved address"| C1
  CP -->|"control plane: resolved address"| C2
  C1 -->|"gameplay data: input / RPC"| S
  C2 -->|"gameplay data: input / RPC"| S
  S -->|"gameplay state: authoritative changes"| R
  R -->|"gameplay state: replicated view"| C1
  R -->|"gameplay state: replicated view"| C2
  S -->|"service boundary: validated results"| DB
  S -->|"operations data"| O
  CP -->|"control-plane events"| O
```

The arrows are intentionally labelled. Identity and match selection are control-plane work. Player commands and replicated world state are the gameplay data plane. Persistence and observability cross the process boundary, but neither is automatically implemented merely because a UE server target exists.

## Dedicated Server, Listen Server, and Client

| Mode | Local player | Presentation workload | Authority | Appropriate evidence lane |
|---|---:|---:|---|---|
| Dedicated server | No | Headless by design | Authoritative match process | Separate process, explicit listen address/port, connection and map logs |
| Listen server | Yes, the host | Renders and simulates | Host process is authoritative | Fast local multiplayer iteration; account for host advantage |
| Client | One local participant | Renders input and presentation | Presents a replicated approximation; owns only permitted requests | Connection, local prediction, correction, and received-state evidence |

The editor can launch an editor-hosted server with `-server`, but that runtime mode is not the same artifact as a compiled `Server` target. Likewise, a listen-server two-player PIE run is useful learning evidence, yet it does not prove that a dedicated, cooked, headless artifact works.

## Prerequisites and Source-Build Boundary

Epic's retained Lyra dedicated-server tutorial begins from an Unreal Engine source build and a C++ project. Treat those as an explicit boundary for reproducing that tutorial, rather than assuming an installed binary engine can produce the same Server and Client targets.

1. Obtain source access through an Epic account linked to an authorized GitHub account and accept the applicable Unreal Engine license terms.
2. Select source compatible with UE 5.8. The release branch is the stable version-bound starting point described by the source record; the active development branch can move beyond the public release or fail to build.
3. Run the source tree's platform-appropriate dependency setup and project-file generation. `Setup.bat` and `GenerateProjectFiles.bat` are retained **Windows/Visual Studio examples**, not macOS commands.
4. Associate a UE 5.8-compatible Lyra project with that source build. Epic's Lyra record places the project under the source-built engine's top-level directory for this association.
5. Confirm the project is a C++ project and that its target rules resolve separate Server and Client products. Target type is a compile-time product choice; it is not created by adding a launch flag after the fact.

Access, licensing, disk space, toolchain availability, and platform SDK entitlement are independent gates. Console source development additionally depends on the platform holder. A Mac host is required for iOS source development, but that fact does not validate a macOS dedicated-server production artifact.

## End-to-End Lyra Path

Lyra is a modular learning project whose experiences activate the gameplay-feature plugins needed for a chosen pawn, mechanics, and map. Keep that modularity visible through the build and runtime path:

1. **Bind versions.** Pair a compatible Lyra sample with the UE 5.8 source build; do not silently mix a later sample revision with the 5.8 corpus.
2. **Choose runtime defaults.** Select the server default map and the game mode or Lyra experience that should become active. Record any bot-count change separately from connection count.
3. **Build products.** Produce the Server and Client targets using the source build and project target rules. Preserve the target, platform, architecture, and configuration in the evidence label.
4. **Cook content.** Cook the server and client content for their respective target lanes. A compiled executable without compatible cooked content is not a runnable milestone.
5. **Start authority.** Launch the server in its own process with logging. It listens on loopback port `7777` in Epic's local example unless an explicit `-port=<PORT_NUMBER>` override is supplied.
6. **Join twice.** Start two distinct client processes and point both at the same `address:port`. A port override on the server must be reflected in both destinations.
7. **Prove gameplay.** Identify the loaded map/game mode or experience, then observe an action whose outcome is resolved by the server and seen from both client viewpoints.
8. **End deliberately.** Capture match/process shutdown evidence rather than treating a force-killed process as a graceful lifecycle proof.

This path proves local gameplay wiring. Epic's tutorial explicitly leaves internet discovery, frontend flow, fleet deployment, and expanded production gameplay as further work.

## macOS Development Path and External Verification Gates

The official source record says packaging for macOS needs no additional host software, but artifacts still belong to a selected target platform. The retained dedicated-server tutorial itself uses Windows File Explorer, Visual Studio, Win64, WindowsServer, WindowsClient, and `.exe` commands. Therefore use two separate evidence lanes:

| Lane | What can be claimed | What remains gated |
|---|---|---|
| `macOS-local-development` | Source/project setup with platform-appropriate tools, editor or local multi-process networking, map and gameplay checks, and any locally built artifacts actually observed | Reproduction of Epic's Windows tutorial; Linux/Windows production behavior; cross-platform SDK and packaging results |
| `windows-official-tutorial-shape` | The documented Windows target, cook, and `.exe` command sequence when it is actually run on Windows | macOS or Linux equivalence |
| `external-production-platform` | Only results from the named external host, toolchain, architecture, network, and packaged artifact | Any platform not exercised by that run |

For a macOS-only study session, it is truthful to validate the architecture and local connection flow while marking a Windows or Linux packaged Server target `EXTERNAL VERIFICATION REQUIRED`. Do not translate `.bat`, Win64, or `.exe` examples into an asserted Epic macOS recipe. Use the source tree's actual platform tooling and report the exact target that completed.

## Reading Route

Use this order to turn the milestone into an operating model:

1. Read [Build, Cook, Package, and Run](ue58-build-cook-package-run.md) to separate targets, binaries, cooked content, staging, launch URLs, and platform evidence.
2. Read [Authority, Replication, RPCs, Ownership, and Movement](ue58-authority-replication-rpcs.md) to follow one input from prediction through authoritative mutation and eventual observation.
3. Then investigate replication-system scaling, sessions and online services, network testing/profiling, and deployment/operations as distinct concerns. Those layers should refine the working two-client baseline, not replace it.

Return to this handbook after each layer and ask whether the new mechanism changes the control plane, the gameplay data plane, the authoritative simulation, or only the evidence around them.

## Lyra Trace: Process Start to Two Connected Players

### Lyra trace

This trace is an investigation sequence, not an assertion that every Lyra experience has identical content:

1. The Server target starts with a configuration and cooked content set, chooses a map, and activates that map's configured game mode or Lyra experience.
2. The process binds `7777` or the recorded override and begins accepting gameplay connections. Its log must distinguish startup success from merely creating a process.
3. Client A starts with the server URL, creates a connection, receives its player/controller/pawn view, and activates the experience-dependent features needed by that map.
4. Client B repeats the join as a separate process and connection. A second local viewport or bot is not automatically evidence of a second network client.
5. Client A submits an action. Local presentation may respond immediately, but the server remains responsible for the authoritative outcome.
6. The server mutates replicated state. Client A observes acknowledgement or correction; Client B observes the corresponding remote result through its replicated view.
7. Logs and client captures tie the same action to the loaded map/experience and both connection identities.

When a step fails, stop at that boundary. A successful session lookup does not prove a gameplay join; a successful join does not prove the correct experience; a local cosmetic effect does not prove authoritative mutation.

## Verification Exercise: Server Plus Two Clients

### Verification exercise

Create one evidence directory or run note with the following checklist. Use observed values; do not copy example output as if it were a result.

- [ ] **Truthful platform label:** host OS, target platform, architecture, engine/Lyra revision, build configuration, and whether the lane is editor-hosted, locally built, packaged, or externally verified.
- [ ] **Server startup:** command or launcher settings, process identifier, startup timestamp, and a log excerpt showing that the server reached its listening/game-ready state.
- [ ] **Address and port:** evidence for port `7777`, or the explicit server override plus matching destinations used by both clients.
- [ ] **Two clients:** two process identifiers and two distinct connection/join records. Name Client A and Client B consistently across captures.
- [ ] **Map and game mode:** observable server evidence for the loaded map and active game mode or Lyra experience; do not infer this only from a client menu.
- [ ] **Authoritative action:** one input from Client A whose server-side acceptance or state mutation is recorded, plus the resulting observation on Client A and Client B.
- [ ] **Shutdown:** match-end or shutdown request, server response, disconnect behavior for both clients, and final process exit status.

Pass only when all seven evidence classes agree. Mark a missing external platform run as pending; never relabel a macOS editor run as a Windows or Linux packaged-server result.

## Failure Checklist

- **Process starts, no listener:** confirm this is a server runtime lane, inspect the requested port, and check for bind conflicts.
- **Client times out:** compare its `address:port` with the actual listener and verify that server and client were launched as separate processes where the example requires it.
- **Unexpected map or menu:** set and record the server default map, then verify the associated game mode or Lyra experience and cooked dependencies.
- **Executable exists, assets fail:** rebuild the correct target only after confirming that matching content was cooked and staged for it.
- **One apparent player only:** distinguish a bot, local viewport, and listen-server host from two independent network connections.
- **Action appears only on the initiating client:** separate cosmetic prediction from a server-resolved change; inspect the authoritative log and the second client's view.
- **Server target unavailable:** re-check the source-build/C++ boundary and target rules; a runtime `-server` flag does not manufacture a compiled Server target.
- **Works in editor, fails packaged:** treat editor, target binary, cooked content, staging, and platform as different artifacts and compare them explicitly.
- **macOS result presented as tutorial reproduction:** relabel it as local macOS evidence and retain the Windows or deployment-platform gate.
- **Shutdown evidence is a force kill:** record that as crash/forced termination evidence, then add a separate graceful lifecycle test.

## See Also

- [Build, Cook, Package, and Run](ue58-build-cook-package-run.md)
- [Authority, Replication, RPCs, Ownership, and Movement](ue58-authority-replication-rpcs.md)
