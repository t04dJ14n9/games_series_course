# Build, Cook, Package, and Run

> Sources: Epic Games, Unreal Engine 5.8 documentation, 2026-07-17
> Raw: [Command-Line Arguments in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/command-line-arguments-in-unreal-engine.md); [Downloading Source Code in Unreal Engine. | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/downloading-source-code-in-unreal-engine.md); [Lyra Sample Game in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/lyra-sample-game-in-unreal-engine.md); [Packaging Your Project | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/packaging-your-project.md); [Setting Up Dedicated Servers in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/setting-up-dedicated-servers-in-unreal-engine.md); [Unreal Engine Build Tool Target Reference | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/unreal-engine-build-tool-target-reference.md); [Using Steam Sockets in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/using-steam-sockets-in-unreal-engine.md)
> Updated: 2026-07-17

## Overview

A runnable dedicated server is the intersection of two products: compiled code for a specific Unreal Build Tool target and cooked content for a specific target platform. Staging assembles those products with runtime dependencies and configuration; packaging makes a distributable layout; launch arguments choose the map or destination, URL options, process flags, and port.

Keep those operations distinct. “Build succeeded” does not prove that content was cooked. “Package succeeded” does not prove that a server loaded the intended map. “A process exists” does not prove that it is listening or accepting the expected Client artifact.

### Sources

This article synthesizes the reviewed UE 5.8 target, source-access, Lyra, command-line, dedicated-server, packaging, and Steam Sockets records listed above. The retained tutorial commands are qualified by their documented platform.

### Raw

The `Raw` metadata line is the exact manifest-assigned source set in deterministic title/path order. It is the source boundary for this article.

## Backend Lens: Build Artifacts Are Target- and Content-Specific

### Backend lens

A container image normally binds code, runtime dependencies, configuration defaults, and an architecture. A UE deliverable has an additional binding: cooked assets and maps are transformed for the selected target platform and must agree with the binary that loads them.

Use this identity for every artifact and evidence record:

```text
engine revision + project revision + target + platform + architecture + configuration + cook set
```

Two files called “server” are not interchangeable when any field differs. A Development Server binary plus stale client-oriented cooked content is not the same deployable as a freshly staged Development Server product. Promote the tuple, not a filename.

## Target and Artifact Illustration

```mermaid
flowchart LR
  SRC["Project C++ and plugins"] --> UBT["Unreal Build Tool + TargetRules"]
  UBT --> E["Editor target binary"]
  UBT --> G["Game target binary"]
  UBT --> C["Client target binary"]
  UBT --> S["Server target binary"]

  ASSET["Maps, assets, config"] --> COOK["Cook for selected target platform"]
  COOK --> CC["Cooked content + dependency closure"]

  E --> ITER["Editor iteration lane"]
  G --> STAGE["Stage"]
  C --> STAGE
  S --> STAGE
  CC --> STAGE
  STAGE --> PKG["Packaged / deployable layout"]
  PKG --> RUN["Run with map or address + flags"]
  RUN --> EV["Evidence: map, port, connections, exit"]
```

The graph is not a promise that one stage directory should contain all three runtime binaries. It shows the dependency relationship: each promoted runtime lane combines its intended target product, compatible cooked content, required files, and launch configuration.

### Artifact matrix

| Target | Product intent | Local presentation | Content expectation | Minimum proof |
|---|---|---|---|---|
| Editor | Authoring and editor-hosted play/tools | Yes | Editor-visible source assets plus any iterative cook path | Opens the project and runs the intended editor test lane |
| Game | General standalone game runtime | Yes | Cooked runtime content for the target platform | Loads the selected map in a standalone runtime |
| Client | Client-oriented multiplayer product | Yes | Client content, UI, maps, and dependencies needed to join | Connects to the matching server and presents replicated state |
| Server | Headless authoritative product | No local player or rendering workload | Server content, gameplay maps, modes/experiences, and dependencies | Listens, loads the expected authority world, and accepts clients |

The exact modules and plugins included in each row come from project target rules and configuration. Inspect resolved output rather than assuming every project uses identical exclusions.

## Source Build and Project Requirements

Epic's retained Lyra dedicated-server procedure requires an Unreal Engine source build and a C++ project before producing Server and Client targets. Reproduce that boundary explicitly:

1. Link an authorized GitHub account to an Epic account, accept the Unreal Engine license terms, and obtain the UE 5.8-compatible source.
2. Prefer the release branch for a stable version-bound baseline. Treat the active development branch as moving and potentially unbuildable.
3. Fetch dependencies and generate project files with the source tree's platform-appropriate scripts and toolchain.
4. Place or associate the compatible Lyra project as required by the source build, then generate the project's native workspace.
5. Confirm C++ target rules exist and resolve for every target/platform/configuration in the planned artifact matrix.

The retained commands below are source-record examples, not portable shell commands:

```bat
rem Windows source-build examples
Setup.bat
GenerateProjectFiles.bat
```

Do not rename those commands as macOS instructions. On other hosts, use the scripts actually supplied for that platform and record what ran. Platform SDK access remains a separate entitlement and toolchain gate.

## Server and Client Target Rules

Unreal Build Tool targets describe the product being compiled: Editor, Game, Client, Server, or a standalone Program. `TargetRules` can inspect the resolved platform, configuration, architecture, toolchain, plugins, and build environment, then select target type, modules, plugins, linking, logging, checks, optimization, and platform-specific output.

For a dedicated-server project, review the Server and Client rules as product definitions:

- A **Server target** selects `Server` as its target type and omits local-client concerns through compile-time rules. It is not equivalent to launching an Editor or Game binary with `-server`.
- A **Client target** selects the client product and should include the gameplay presentation, connection, and plugin surface needed to join the server.
- Shared gameplay modules belong in both only when both products require them. UI-only or server-only dependencies should not leak across the boundary by accident.
- Experimental or deprecated `TargetRules` switches need an explicit project decision. Backward-compatible defaults can hide upgrade work, so record the resolved settings when moving engine versions.

Use target-rule names and generated output paths from the actual project. A copied `<PROJECT_NAME>Server` placeholder is not evidence that the project's Server target was generated or built.

## Build Configurations

Configuration controls diagnostics and optimization independently of target type. The common configurations available to a given project/toolchain may include Debug, DebugGame, Development, Test, and Shipping variants; use the generated build matrix as the authority for what is actually supported.

| Configuration intent | Useful evidence | Risk if mislabelled |
|---|---|---|
| Diagnostic configuration | Symbols, checks, verbose logs, reproducible debugger attachment | Performance is not representative of a release lane |
| Development | Iteration with meaningful diagnostics and more optimization | Easy to mistake for a production-hardened artifact |
| Test, when configured | More release-like behavior with selected test/profiling access | Availability and feature surface are project-dependent |
| Shipping | Player-facing optimized binary; the source record notes no console access | Reduced interactive diagnostics makes first-line incident work harder |

Name target and configuration together: `Server Development` and `Client Development`, for example. “Development build” alone does not identify whether the artifact is authoritative, playable, or editor-hosted.

## Maps, Game Modes, and Server Defaults

The server must load a gameplay world whose game mode or Lyra experience can create the intended authoritative match. A successful compile cannot catch every map-selection or content-reference error.

Before cooking:

- Set and record the server default map rather than relying on whichever editor map was last open.
- Verify the map resolves the intended game mode and, for Lyra, the intended experience/gameplay-feature activation.
- Include the map and its dependency closure in the cook set.
- Keep bot count separate from player connection count. Changing Lyra's bots can simplify an observation, but bots do not prove two client connections.
- Decide whether clients need the same map content, a frontend map, or both, then verify each target's cook set.

At runtime, capture the map and game mode/experience from authoritative evidence. A client showing the expected environment is supporting evidence, not a substitute for the server's loaded-world record.

## Cooking

Cooking transforms authoring assets into platform-consumable runtime data, follows referenced dependencies, and emits optimized non-editor content. It is target-platform work, not just file copying.

| Cook lane | Behavior | Best use | Completion evidence |
|---|---|---|---|
| By the book | Precomputes a selected content set before execution | Repeatable staging, packaging, CI, and promotion | Cook report plus expected maps/assets in the staged result |
| On the fly | Serves content as a target requests it | Fast iteration where a cook service is deliberately part of the lane | Target requests succeed and the external cook service is recorded |

Epic's Lyra dedicated-server record requires server and client content to be cooked for their respective targets after the executables are built. Prefer by-the-book evidence for a self-contained milestone. An on-the-fly run is valid iteration evidence only when it is labelled as dependent on that service.

Cooking is also where an omitted map, disabled plugin, stale redirect, or platform-incompatible asset often becomes visible. Retain the first root-cause error rather than reporting only the later packaging failure.

## Staging and Packaging

Epic describes packaging as orchestration across separate operations: build, cook, stage, package, deploy, and run. The editor's packaging action uses Unreal Automation Tool, and CI can call the same automation layer. Keep the boundaries observable:

1. **Build** creates the selected code product.
2. **Cook** creates platform data for the chosen content set.
3. **Stage** assembles binaries, cooked content, configuration, and runtime dependencies into a testable directory.
4. **Package** converts that staged result into the selected distributable form. Pak files or chunks may be part of that form, but they are not the definition of cooking.
5. **Deploy** transfers or installs the product on a target environment.
6. **Run** starts it with explicit map/address and process parameters.

Test the staged directory before adding distribution machinery. Hash or otherwise identify promoted artifacts, retain automation logs, and record any configuration injected after staging. Never use a successful client package as evidence that the server package contains its headless binary and authoritative map set.

## Command Lines, Addresses, and Ports

Unreal launch syntax separates an optional map or server URL from process arguments:

```text
<EXECUTABLE> [URL_PARAMETERS] [ARGUMENTS]
```

Question-mark options belong to the map/server URL; dash-prefixed flags and key-value pairs are process arguments. Custom flags do nothing unless project code reads and parses them.

Epic's command-line source includes this **Windows UnrealEditor local example**, run as two separate processes:

```text
UnrealEditor.exe MyGame.uproject /Game/Maps/BonusMaps/BonusMap.umap -server -port=7777 -log
UnrealEditor.exe MyGame.uproject 127.0.0.1:7777 -game -log
```

That is an editor-hosted server/client test shape, not a compiled Server/Client artifact claim. Epic's dedicated-server tutorial separately retains these **Windows/Win64 packaged-target examples**:

```text
./Binaries/Win64/<PROJECT_NAME>Server.exe -log
./Binaries/Win64/<PROJECT_NAME>Client.exe 127.0.0.1:7777 -WINDOWED -ResX=800 -ResY=450
```

The default local example listens on loopback port `7777`. To change it, add the server's documented override and update every client destination:

```text
-port=<PORT_NUMBER>
```

Do not include shell prompts, make-believe output, or both launches on one process line. For remote tests, replace loopback with the address actually reachable from the client environment and record firewall, network-driver, and address-translation assumptions separately.

Steam Sockets is a separate network-driver choice. Its source workflow enables the plugin, restarts the editor, and changes the project's engine configuration. Treat that configuration and plugin as part of the target artifact; do not introduce Steam transport merely to conceal a failing basic local IP test.

## macOS Development Versus Production Deployment

The packaging source says Windows and macOS packaging require no additional host software, but the output remains compatible with the selected target platform. That statement does **not** make Epic's Windows Lyra dedicated-server walkthrough a macOS walkthrough.

Use explicit lanes:

### macOS conceptual and local-development lane

- Use UE 5.8 source and the platform-appropriate dependency/project-generation tools actually present in the source tree.
- Validate target-rule discovery, map defaults, local multi-process connections, and any Editor/Game/Client/Server artifact that the macOS toolchain truly produces.
- Record the produced executable name and path from the build output rather than translating `.exe` examples by guesswork.
- Label editor-hosted, staged, and packaged results separately.

### Production deployment lane

- Build and cook for the deployment platform with its supported toolchain and prerequisites.
- Run the staged artifact on the actual OS, architecture, filesystem, network, and service environment.
- Verify listener binding, two-client compatibility, startup/readiness, logging, and shutdown there.
- Keep console, iOS, Windows, Linux, and other platform entitlements as external gates until the corresponding environment is exercised.

Cross-compilation and behavioral equivalence are not implied by a successful macOS local run. Report `EXTERNAL VERIFICATION REQUIRED` for every target-platform matrix cell that has no observed run.

## Lyra Trace: Target to Cooked Runtime

### Lyra trace

1. A UE 5.8-compatible Lyra project is associated with the source-built engine. Its target rules select Server and Client products for a named platform/configuration.
2. The build resolves shared modules and the product-specific plugin/module surface, emitting binaries labelled by target identity.
3. The chosen server map points to the intended game mode or Lyra experience. That experience activates its required gameplay-feature plugins.
4. The cook follows the map and experience dependencies for the server lane; the client lane receives the presentation and connection content it needs.
5. Staging assembles each binary with compatible cooked data, runtime libraries, configuration, and plugins.
6. The Server product starts first and binds `7777` or its recorded override. Client products receive the same address and port as their launch URL.
7. Runtime logs prove that the cooked map and experience loaded, not merely that the binary was found.

If the process reaches step 6 but fails at step 7, return to map selection, cook scope, and staged plugins before changing networking code.

## Verification Exercise: Artifact Matrix

### Verification exercise

Create this matrix for the project and replace every placeholder with an observed result. `N/A` requires a reason; an unsupported or unavailable platform is `EXTERNAL VERIFICATION REQUIRED`, not a pass.

| Target | Platform / architecture | Configuration | Build evidence | Cook/stage evidence | Runtime evidence | Status |
|---|---|---|---|---|---|---|
| Editor | `<observed>` | `<observed>` | Workspace and editor product | Iteration lane identified | Intended map/test opens | Pending |
| Game | `<observed>` | `<observed>` | Game product path/hash | Matching cooked map set | Standalone map loads | Pending |
| Client | `<observed>` | `<observed>` | Client product path/hash | Client cook/stage report | Connects to named server artifact | Pending |
| Server | `<observed>` | `<observed>` | Server product path/hash | Server cook/stage report | Headless map, port, and joins proven | Pending |

For the Server and Client rows, also retain:

- exact engine and Lyra/project revisions;
- target-rule identities and automation command/configuration;
- port `7777` or the explicit override and matching client URLs;
- two distinct client joins to the same Server artifact;
- authoritative map/game mode or experience evidence;
- clean or explicitly classified process exits.

The matrix passes only when every claimed row can be reconstructed from its inputs. A successful Editor row does not fill the Server row.

## Troubleshooting

| Symptom | First boundary to inspect | Evidence to collect |
|---|---|---|
| Server target is absent | Source-build/C++ project and target-rule discovery | Generated targets and build-system diagnostic |
| Server binary exists but exits immediately | Launch context, configuration, staged dependencies | Full command, working directory, first fatal/error, exit code |
| Map is missing | Cook set and dependency closure | Selected maps, cook report, staged content |
| Wrong map or experience loads | Server default map and runtime URL | Authoritative startup/map/game-mode evidence |
| Client cannot connect | Listener, address, port, and network driver | Server bind record and exact client destination |
| Port override fails | Argument placement and destination mismatch | Server process arguments plus both client URLs |
| Local IP works, Steam path fails | Plugin restart/configuration and driver selection | Resolved NetDriver configuration and loaded plugins |
| Editor run passes, package fails | Artifact identity and stage layout | Target/platform/configuration/cook tuple for both runs |
| macOS run is offered as Win64 evidence | Platform label and tutorial qualification | Actual host/target/toolchain; retain external gate |
| Shipping incident lacks console tools | Configuration choice and observability design | Packaged logs/metrics and reproducible Development comparison |

Fix the earliest failing boundary and rerun from that boundary. Rebuilding everything can erase the distinction between stale content, wrong target, and runtime networking failure.

## See Also

- [UE 5.8 Dedicated-Server Handbook](ue58-dedicated-server-handbook.md)
- [Authority, Replication, RPCs, Ownership, and Movement](ue58-authority-replication-rpcs.md)
