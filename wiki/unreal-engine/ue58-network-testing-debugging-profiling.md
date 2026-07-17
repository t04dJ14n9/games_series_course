# Testing, Network Emulation, Debugging, and Profiling in Unreal Engine 5.8

> Sources: Epic Games, Unreal Engine 5.8 documentation, 2026-07-17
> Raw: [Console Commands For Network Debugging in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/console-commands-for-network-debugging-in-unreal-engine.md); [Logging for Networked Games in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/logging-for-networked-games-in-unreal-engine.md); [Oodle Network | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/oodle-network.md); [Performance and Bandwidth Tips for Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/performance-and-bandwidth-tips-for-unreal-engine.md); [Testing Multiplayer in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/testing-multiplayer-in-unreal-engine.md); [Testing and Debugging Networked Games in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/testing-and-debugging-networked-games-in-unreal-engine.md); [Using Network Emulation in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/using-network-emulation-in-unreal-engine.md); [Using the Network Profiler in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/using-the-network-profiler-in-unreal-engine.md); [Networking Insights in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/networking-insights-in-unreal-engine.md)
> Updated: 2026-07-17

## Overview

Network testing is a ladder of increasingly representative evidence. A one-process Play In Editor (PIE) run is excellent for fast logic iteration, but shared process state, ideal loopback traffic, editor-only content, and an editor-hosted authority can conceal the failures that appear with separate processes, cooked targets, adverse packet conditions, and production-like hosts.

Use each lane for the question it can answer. Preserve commands/configuration, per-process logs, network conditions, profiler or trace captures, observed client behavior, and a conclusion tied to measurements. A video of “it looked smooth” is useful context, not a network diagnosis.

### Sources

This article consumes the nine reviewed UE 5.8 debugging, tracing, and optimization records listed above. It retains source qualifications: Network Profiler capture needs a build with stat tracking; server and client captures expose different information; some console catalog entries are deprecated; and the Oodle trainer command retained by Epic uses a legacy executable spelling that must not be copied as a UE 5.8 executable claim.

### Raw

The `Raw` metadata line is the exact manifest-assigned source set. Commands reproduced below come from those records; placeholders remain placeholders until a project records a supported setting and observed value.

## Backend Lens: Tail Latency Becomes Visible Correction

### Backend lens

A request service can hide a slow response behind a loading state. A real-time client often exposes delay as late state, prediction error, correction, rubber-banding, missed input windows, or an ability that appears to start and then is rejected.

Reason about one authoritative observation as a chain:

```text
input sampling and local prediction
+ client send scheduling
+ network path to server
+ server receive queue and tick scheduling
+ authoritative validation/simulation
+ replication selection and send scheduling
+ network path to client
+ client receive, reconciliation, and presentation
= observed response and correction behavior
```

This is a diagnostic decomposition, not a formula that guarantees independent terms. Queues interact: a late server tick can bunch packets, loss can trigger later delivery behavior, and a saturated send budget can defer lower-priority state. Inspect distributions and aligned events, especially high-percentile tick/correction delay, instead of relying on averages alone.

## Test-Lane Illustration

```mermaid
flowchart LR
  P1["Single-process PIE<br/>fast logic iteration"] --> P2["Multi-process PIE<br/>separate instance context"]
  P2 --> ST["Standalone client + separate editor-hosted server"]
  ST --> PK["Built Client + Server<br/>matching cooked content"]
  PK --> EM["Repeatable packet emulation<br/>lag, jitter, loss, duplication, reordering"]
  EM --> RT["Target-like remote host<br/>real routing and process lifecycle"]
  RT --> SOAK["Automated matrix / soak<br/>resource and recovery evidence"]

  P1 -.->|"does not prove"| PK
  P2 -.->|"does not prove public reachability"| RT
  EM -.->|"does not reproduce every real network"| RT
```

Advancing right increases realism and cost; it does not make earlier lanes useless. When a later lane fails, return to the narrowest lane that still reproduces the problem while preserving the later-lane evidence.

## PIE, Standalone, Client, and Dedicated-Server Lanes

| Lane | Process/artifact shape | Best question | Evidence limit |
|---|---|---|---|
| Single-process PIE | Several play worlds/windows in one editor process | Does basic authority/replication logic behave during rapid iteration? | Shared process, editor state, and ideal local conditions can mask isolation and artifact failures |
| Multi-process PIE | Editor launches separate instances; settings can add a dedicated server and choose ports | Does the problem depend on process/instance context or editor multiplayer configuration? | Still an editor-hosted workflow and not proof of packaged Server/Client targets |
| Standalone client to separate server | Standalone process connects directly or through project session flow | Does address, port, connection, and session-to-network handoff work across processes? | Artifact may still be editor-derived; record the actual target and content lane |
| Built Client + built Server | Distinct target products with matching cooked/staged content | Does the deliverable pair load the intended world and exchange compatible gameplay traffic? | A local pass does not prove remote routing, fleet integration, or production capacity |
| Target-like remote run | Promoted artifacts on intended OS/architecture/network class | Do listener, routing, timing, resource, and lifecycle assumptions hold? | One run is not a load curve, failure matrix, or soak |

Editor multiplayer settings choose player count and, when single-process mode is disabled, expose separate-instance, server, and port options. “Run Dedicated Server” adds an editor-launched dedicated instance; it does not compile a `Server` target. Standalone clients are not automatically attached to that separate server process, so connect them explicitly through the project's session flow or a direct address.

A standalone client can connect with the documented console shape:

```text
open 127.0.0.1:<PORT>
```

Replace the placeholder with the observed listener. Loopback proves only a local route.

## Multi-Process Test Topology

Use one authority and at least two genuinely separate client processes when the assertion involves ownership, per-connection relevancy, or what one player sees about another.

```text
orchestrator/test harness
├── server process: map/experience, listener, authority logs, trace/profile
├── client A: identity A, input script, prediction/correction logs, capture
└── client B: identity B, observer/ownership assertions, logs, capture
```

For each process retain:

- artifact identity: engine/project revision, target, platform, architecture, configuration, and cook set;
- process identity, complete launch command or structured configuration, working directory, start/stop time, and exit classification;
- unique log/capture path and a correlation ID that contains no account credential;
- role, local controller/player identity, connection endpoint, selected network driver, map, game mode or Lyra experience; and
- synchronized enough clocks or explicit synchronization markers to align the trace.

In a debugger, record the world/process context, local role, owning connection, and connection pointer before interpreting a breakpoint. The same gameplay type can exist as authority, autonomous proxy, and simulated proxy in different instances.

## Latency, Jitter, Loss, Duplication, and Reordering

Treat packet impairments as independent test dimensions:

| Dimension | Meaning | Failure it can expose |
|---|---|---|
| Latency | Added one-way delay in one or both directions | Prediction window growth, late validation, timeout assumptions |
| Jitter | Variation in delay over time | Queue bursts, unstable smoothing, deadline races |
| Loss | Packets discarded according to the selected profile | Incorrect reliability assumptions, delayed state, recovery gaps |
| Duplication | A packet is delivered more than once when the active emulator supports it | Non-idempotent application behavior or duplicate event handling |
| Reordering | Delivery order changes when the active emulator supports it | Sequence assumptions and stale-state application defects |

The source documents editor profiles and generic command/configuration forms. Discover the settings supported by the actual UE 5.8 build and record them; do not invent a setting name from another engine version.

```text
NetEmulation.<SETTING_NAME> <VALUE>
```

```ini
[PacketSimulationSettings]
<SETTING_NAME>=<VALUE>
```

Use asymmetric tests because upstream input/RPC impairment and downstream replicated-state impairment produce different symptoms. Start with one changed dimension, then run named combinations. Record the resolved values from each process and restore a zero-impairment control run after injection.

Local emulation is deterministic input to a test, not a complete model of congestion, route changes, MTU, relay behavior, wireless contention, or an overloaded server.

## Logging and Connection Diagnostics

Raise the narrowest useful categories only for the time needed. Very-verbose traffic logs can change timing, produce large files, and expose data that needs redaction.

Launch-time logging is necessary for failures before interactive console access:

```text
-LogCmds="LogNetTraffic VeryVerbose"
```

Runtime and persistent forms retained by the source are:

```text
Log LogNetTraffic Verbose
```

```ini
[Core.Log]
LogNetPackageMap=Log
LogNetTraffic=Verbose
LogRep=VeryVerbose
```

Build a connection timeline from both ends: listener/bind, client destination, driver creation, handshake/acceptance, connection identity, player-controller/pawn lifecycle, travel, close reason, and process exit. Do not call a session join callback a network connection.

The console catalog can be inspected in the running build:

```text
DumpCVars
DumpCCmds
```

Networking controls commonly use `net.` and `p.net.` prefixes; Iris-specific controls use `net.iris.`. Some entries in the retained catalog are deprecated, so query the actual command/variable help and replacement before adding one to a runbook. State-changing commands belong in controlled tests.

## Network Insights and Profiling

Use different tools for different questions:

- **Network Insights** aligns network activity with an Unreal trace and is useful for temporal investigation alongside frame/tick events. The retained testing guide identifies it as a profiling path; select capture channels and invocation supported by the tested build rather than copying an unverified command here.
- **Network Profiler** produces a tokenized capture for aggregate and frame-level traffic analysis. It can attribute bytes/counts to actors, properties, RPCs, objects, bunches, and socket sends.
- **Logs/debug commands** explain lifecycle and selected state but are not a bandwidth profile.
- **Server CPU/frame profiling** is required when the visible symptom originates in authority tick or replication preparation rather than the wire.

Network Profiler requires stat tracking, typically in a debug or editor build with `STATS` active. The retained capture controls are:

```text
networkprofiler=true
netprofile enable
netprofile disable
```

Record whether a capture came from server or client. A server capture includes actor and property replication detail across its connections; a client capture primarily details RPC traffic sent by that client. They are complementary, not interchangeable.

Oodle Network is compression rather than interest management. Its dictionaries are trained offline from representative server captures, with separate input/output dictionaries and retraining after meaningful protocol changes. `-OodleCapturing` belongs on the server capture executable; clients connect normally. The source retains a trainer example spelled `UE4Editor.exe`, which is a legacy example—use the actual editor executable supplied by UE 5.8. Confirm packaged dictionary presence and inspect observed compression with `stat OodleNetwork`; never infer latency or CPU improvement from compression ratio alone.

## Replication Debugging

Debug from authority outward:

1. Did the server accept the connection and create the expected controller/pawn?
2. Did the command reach a server-owned route, pass validation, and mutate authoritative state?
3. Is the actor/component/subobject registered for the active replication path and lifetime?
4. Did the property become dirty or reach its polling/update opportunity?
5. Was the object relevant/eligible for this connection, awake, and prioritized within budget?
6. Did serialization and packet send occur, and did the client receive/apply the state?
7. Did a RepNotify, prediction-reconciliation path, or presentation layer produce the observed result?

Check ownership and local role in the failing process. An RPC invoked on an object the client does not own may never route as the author expects. A dormant actor must be woken before changing replicated state. A component or subobject must participate in the replicated lifecycle, not merely exist on both processes.

For Replication Graph, inspect node routing and per-connection gathered membership. For Iris, first prove the Experimental path is active, then inspect handle/lifetime, fragments/state dirtiness, connection filters, prioritization, and serializers. They are alternative network-driver paths, so avoid mixing their diagnostics.

Optimize only after locating the missed or delayed boundary. The source's bandwidth order is a useful review sequence: avoid unnecessary replication, reduce update rate, use dormancy, apply relevancy, then consider lowering client tick rate. Also avoid sending derivable state, use adequate quantized types, and remember that `FName` RPC parameters generally send string content on each call.

## Metrics and Server Tick Budgets

There is no universal good tick budget in this source corpus. Derive one from the project's target tick rate, platform, player count, gameplay workload, and service headroom, then report observed distributions.

| Signal | Why it matters | Pair it with |
|---|---|---|
| Server tick/frame time, median and tail | Long authority frames delay receive, simulation, and replication | CPU scopes, runnable-thread/host contention, actor/connection counts |
| Replication gather/filter/prioritize/serialize time | Identifies preparation cost before packets leave | Active replication path and candidate/eligible/sent counts |
| Per-connection bytes/packets/bunches and saturation | Exposes send-budget pressure and traffic outliers | Actor/property/RPC breakdown from a server capture |
| RTT/loss/emulation state by direction | Explains transport delay and missing traffic | Resolved emulator values and timestamps |
| Correction count, magnitude, and delay | Connects network/server behavior to player-visible reconciliation | Input ID, server decision, authoritative state, client receive/apply |
| Queue/deferred work and update age where instrumented | Reveals starvation hidden by aggregate bandwidth | Relevancy, priority, dormancy, and update rate |
| CPU, memory, descriptor/socket counts, and process exits | Detects resource or lifecycle failure in soaks | Artifact, host, connection churn, and time window |

Do not average away spikes or combine server and client metrics under one “FPS” label. State the clock, aggregation window, sample count, warm-up, and instrumentation configuration.

## Failure-Injection Matrix

| Injection | Hold constant | Observe | Correctness gate |
|---|---|---|---|
| Added upstream latency | Downstream path, server workload | Input-to-server validation and prediction horizon | No unauthorized local outcome becomes authoritative |
| Added downstream latency | Upstream path, workload | State age, interpolation, correction timing | Client converges to server truth |
| Jitter burst | Mean configured delay and gameplay script | Packet/tick bunching and smoothing | No stale callback/state overwrites newer authority |
| Upstream loss | Downstream path | Commands/RPCs, retries where applicable, server decisions | Reliability expectations match the actual RPC/state path |
| Downstream loss | Upstream path | State delivery/update age and correction | Relevant state eventually recovers under the tested supported behavior |
| Duplication | Other impairment values | Duplicate application-level effects | Gameplay side effects remain authority-controlled/idempotent as designed |
| Reordering | Other impairment values | Sequence/state age handling | Older data does not incorrectly replace newer accepted state |
| Server tick stall/load step | Network profile | Receive queues, replication delay, process responsiveness | Stall is identified as server-side, not misreported as pure network loss |
| Dormancy/relevancy boundary crossing | Movement script and population | Wake, eligibility, first update after entry | Correct clients see the actor; excluded clients do not |
| Disconnect during travel | Destination/artifacts | Cleanup, session state, reconnect policy | No ghost connection/player or duplicated durable result |

Run a clean control before and after each injection. Where the emulator cannot reproduce a dimension, mark it unsupported and use an external test environment rather than claiming coverage.

## Lyra Trace: Diagnose a Late Correction

### Lyra trace

Select one representative predicted Lyra action and verify its actual route in the chosen experience; do not assume every ability or movement action follows the same implementation.

1. Assign an input/action correlation ID and capture the autonomous client's local timestamp, predicted state, local role, and owning controller/connection.
2. Record client send scheduling and the resolved upstream impairment profile.
3. On the server, capture receive time, connection/object identity, validation decision, authoritative tick, and resulting state mutation.
4. Capture replication eligibility/relevancy, dormancy state, priority/update opportunity, serialization, and server send time through the active generic, Replication Graph, or Iris path.
5. Record the resolved downstream impairment and client receive/apply time.
6. Capture the pre-correction predicted state, authoritative state, correction magnitude/duration, and final converged state from the client.
7. Align the Unreal trace or profiler capture with both logs. Attribute the largest measured delay to a boundary; do not infer it from visual timing alone.
8. Repeat under a zero-impairment control and with only one adverse dimension changed.

If the server made the decision late, tuning client smoothing does not fix the authority delay. If the server decided promptly but state was deferred under send pressure, investigate replication work and budget. If delivery was prompt but presentation corrected late, investigate the client reconciliation path.

## Verification Exercise: Evidence Pack

### Verification exercise

Produce one reconstructable evidence pack for a server plus two separate clients under a named adverse network profile. It must contain all of the following:

1. **Commands and configuration:** exact artifact identities, complete launch/configuration inputs, map/experience, addresses/ports, active network driver, log categories, and private values redacted.
2. **Server and client logs:** separate files for the authority and both clients, with process/connection identity, synchronized markers, join/travel, selected action, disconnect, and exit classification.
3. **One resolved network-emulation setting:** record direction, setting name, requested value, observed/resolved value, activation time, and zero-impairment control. A screenshot of an unopened settings panel does not count.
4. **One profiler or trace capture:** Network Profiler, Network Insights, or an appropriate Unreal server trace, labelled with process, build, time interval, and capture configuration.
5. **Observed correction behavior:** the predicted and authoritative states, correction timing/magnitude, final convergence, and what the second client observed.
6. **A measured conclusion:** identify the dominant observed boundary using timestamps/counters/bytes/tick scopes, state uncertainty, and name the next falsifiable test.

The pack fails if it cannot distinguish client A, client B, and server; if commands/configuration are missing; if emulation is requested but not shown active; if the capture covers a different time window; or if the conclusion relies only on appearance.

## Automation Boundaries

Automate process launch, port assignment, log/capture naming, scenario input, impairment setup/reset, artifact collection, timeouts, exit classification, and deterministic assertions. The UE testing guide surfaces Gauntlet and Functional Testing as automation paths, but choose the harness that can own the actual process topology.

The retained source gives an important limit: one Functional Test cannot coordinate assertions across both server and client instances. Keep instance-local assertions local, and use an external orchestrator or project protocol to correlate cross-process milestones. Do not smuggle shared-process assumptions back into a multi-process test.

Some evidence remains observational: visual correction quality, platform overlays, provider login UI, or a profiler interpretation may need a reviewer. Make the automated artifact self-identifying so that review is reproducible. Never let a test pass merely because a process stayed alive; require the intended authority, connections, scenario result, cleanup, and acceptable measured bounds.

## See Also

- [UE 5.8 Dedicated-Server Handbook](ue58-dedicated-server-handbook.md)
- [Authority, Replication, RPCs, Ownership, and Movement](ue58-authority-replication-rpcs.md)
- [Build, Cook, Package, and Run](ue58-build-cook-package-run.md)
- [Iris and Replication Graph](ue58-iris-and-replication-graph.md)
