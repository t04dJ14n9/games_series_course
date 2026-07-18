# Iris and Replication Graph in Unreal Engine 5.8

> Sources: Epic Games, Unreal Engine 5.8 documentation, 2026-07-17
> Raw: [Components of Iris in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/components-of-iris-in-unreal-engine.md); [Glossary of Iris Terms in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/glossary-of-iris-terms-in-unreal-engine.md); [Introduction to Iris in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/introduction-to-iris-in-unreal-engine.md); [Migrate to Iris in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/migrate-to-iris-in-unreal-engine.md); [Replication Graph in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/replication-graph-in-unreal-engine.md)
> Updated: 2026-07-17

## Overview

Generic replication, Replication Graph, and Iris are three different ways to prepare a client's replicated view of an authoritative world. They do not change the authority rule: the server still owns gameplay truth. They change how the server discovers changed state, decides which connections may receive it, orders eligible work, serializes it, and spends a finite packet and CPU budget.

Choose from measured workload and compatibility evidence, not feature-name recency. Replication Graph is an interest-management architecture for the conventional replication path. Iris is a replacement replication system. In Unreal Engine 5.8, Epic marks Iris **Experimental**, **opt-in**, and subject to shipping caution. A network driver uses Iris or Replication Graph, never both.

### Sources

This article is bounded by the five reviewed UE 5.8 records listed above. The records describe Iris concepts, components, operation, migration, and status, plus Replication Graph structure and configuration. Cost models and evaluation procedures below are engineering reasoning aids; they are not benchmark results from Epic or this repository.

### Raw

The `Raw` metadata line is the exact manifest-assigned source set. It preserves Epic's Experimental warning and the documented incompatibility between Iris and Replication Graph.

## Backend Lens: Interest Management Is a Per-Tick Query Plan

### Backend lens

A backend query planner tries to avoid scanning every row for every request. A multiplayer server faces a repeating version of that problem: for each connection and update opportunity, identify network objects that are eligible, changed, important enough, and affordable to send.

| Query-planning idea | Replication counterpart | Limit of the analogy |
|---|---|---|
| Candidate set | Actors or net objects considered for one connection | The set changes with world position, ownership, dormancy, and connection state. |
| Predicate | Relevancy or filter decision | A false result now does not mean the object can never become relevant. |
| Materialized index | Persistent Replication Graph node lists or shared Iris state | The index itself has update and memory costs. |
| Ranking | Priority under a packet budget | Deferred state remains time-sensitive and may affect visible correction. |
| Projection | Selected replicated properties/fragments | Serialization and quantization rules are part of the wire contract. |

The expensive shape to watch is “all candidates times all connections.” Replication Graph attacks it by maintaining reusable actor lists in persistent nodes. Iris attacks repeated work by tracking dirty state, retaining quantized replicated state, and performing shared work before connection-specific filtering and prioritization. Neither removes per-connection work or bandwidth limits.

## Replication-System Choice Illustration

```mermaid
flowchart TD
  W["Profile the representative server workload"] --> Q{"Current path meets CPU, bandwidth, and correction goals?"}
  Q -->|"Yes"| G["Keep generic replication; preserve baseline evidence"]
  Q -->|"No: candidate gathering dominates"| S{"Need established graph-node interest management?"}
  S -->|"Yes"| RG["Replication Graph: configure a custom replication driver"]
  S -->|"No / evaluating replacement system"| E{"Experimental Iris risk explicitly accepted?"}
  E -->|"No"| D["Redesign relevancy, dormancy, update rates, or workload first"]
  E -->|"Yes"| I["Isolated Iris migration and compatibility lane"]
  RG --> V["Run the same workload and compare measured evidence"]
  I --> V
  G --> V
  I -.->|"mutually exclusive on one network driver"| RG
  V --> R{"Regression, unsupported feature, or budget miss?"}
  R -->|"Yes"| B["Return to the recorded known-good path"]
  R -->|"No"| P["Advance only through the project's release gate"]
```

The illustration is a decision process, not a recommendation that every project must migrate. Keep one known-good baseline and change one replication-system variable at a time.

## Selection Matrix

| Dimension | Generic replication | Replication Graph | Iris |
|---|---|---|---|
| Maturity / status in this corpus | Conventional compatibility baseline; no special feature-status warning in the retained sources | Established UE feature in the retained source; no Experimental label there | **Experimental**, opt-in, and “use caution when shipping” in UE 5.8 |
| Configuration model | Actor/component/subobject replication declarations, update frequency, relevancy, priority, dormancy, ownership, and network-driver defaults | Custom replication-driver class selected in engine configuration or by a runtime delegate; persistent and project-specific graph nodes | Iris plugin/target support, registered subobject lists, system settings/runtime opt-in, replication bridge, filters, prioritizers, serializers, and fragments |
| Interest management | Conventional per-actor/per-connection relevancy and priority behavior | Persistent nodes create reusable per-connection actor lists, commonly separating always-relevant, owner-specific, dormancy-aware, and spatial actors | Connection filtering selects eligible net objects; prioritization orders eligible work after shared dirty-state and quantization work |
| Migration cost | Lowest when it is already the project baseline | Requires a graph driver, actor routing policy, node lifecycle, debugging, and representative scale tests | Requires an explicit compatibility audit: push-model behavior, registered subobjects, non-actor fragments, custom serializers, Fast Array behavior, RPCs, and project-specific integrations |
| Compatibility | Baseline for existing replication APIs, subject to each project's custom code | Uses the conventional replication path; project routing must agree with actor lifecycle and dormancy | Retains generic-replication compatibility where possible, but migration changes can be required; custom `NetSerialize` types need Iris treatment or an explicitly vetted reflection path |
| Relationship to the other choices | May be the starting baseline for either evaluation | **Cannot run with Iris on the same network driver** | **Cannot run with Replication Graph on the same network driver** |
| Appropriate use | Small-to-moderate or already-budgeted workloads; first correctness baseline; projects without evidence that another system is needed | Many-client/many-actor workloads where reusable, game-specific interest lists address a measured server cost | Controlled evaluation or migration where the team explicitly accepts Experimental risk and can test every supported platform, gameplay feature, and operational lane |

Do not turn the final row into “Iris is newest, therefore ship it.” A shipping decision requires a project-owned risk acceptance beyond the documentation in this corpus.

## Iris Status and Opt-In Boundary

Iris support is present in the engine, but UE 5.8 does not make it a transparent default for every project. The retained setup record requires the Iris plugin, target support, registered subobject behavior, and system settings. Its sample settings are:

```ini
[SystemSettings]
net.SubObjects.DefaultUseSubObjectReplicationList=1
net.Iris.UseIrisReplication=1
```

If the project's selected push-model mode requires it, enable push model through the corresponding documented project setting as a separate decision. Do not copy a commented sample as proof that the runtime path is active.

The runtime examples are explicit toggles:

```text
-UseIrisReplication=1
-UseIrisReplication=0
```

Record the resolved value on both server and client artifacts, the target/configuration, and the loaded network driver. A launch flag demonstrates requested configuration, not successful migration. The server must still start, accept compatible clients, execute representative gameplay, and reproduce its profiling evidence.

## Iris Operational Flow

Iris separates shared state work from connection-specific packet work:

1. **Registration.** Gameplay begins replication through a replication bridge. Iris creates or reuses a type-level replication protocol, creates an instance protocol for the object, and returns a net handle.
2. **Change notification.** Replication state marks dirty members and notifies the system. If push model is not active for an object, the migration source says Iris can poll it at `NetUpdateFrequency` instead.
3. **Pre-send update.** Iris reads gameplay state in the pre-send phase, quantizes it, and prepares shared replicated state. The retained component record identifies this as the only sending phase that directly reads gameplay data.
4. **Connection selection.** Filters determine which registered objects are eligible for each connection; prioritizers order eligible work against current scheduling and packet constraints.
5. **Data streams.** Net-token information and replication data are written into their respective streams for transport.
6. **Receive and apply.** The receiver resolves tokens/handles, decodes state through the protocol and serializers, and applies it to the receiving gameplay instance.
7. **End replication.** Gameplay ends the object's replicated lifetime through the bridge; stale handle use must not become an application-side cache.

This flow explains the intended savings: quantization and other state preparation can be reused rather than repeated independently for every connection. It does not claim zero copy, zero filtering cost, or a fixed speedup.

## Net Objects, States, Protocols, Fragments, and Handles

Use the terms precisely when tracing an Iris failure:

| Term | Working definition | Diagnostic question |
|---|---|---|
| Net object | Iris's replicated identity corresponding to a gameplay instance | Was replication begun, and is the object's replicated lifetime still active? |
| Net handle | Identifier returned when replication begins and used to address the net object | Does the bridge resolve the handle to the intended live gameplay object? |
| Replication state | Group of members tracked for change and replication | Which member became dirty, and when was its state collected? |
| State descriptor | Description of a state's members and serialization requirements | Did a custom type produce a compatible descriptor or a warning? |
| Replication protocol | Type-level composition of descriptors/fragments shared by compatible instances | Did server and client artifacts build the same network contract? |
| Replication instance protocol | Per-instance locations for outgoing and incoming state | Is the instance bound to the expected memory/state owner? |
| Replication fragment | Adapter that exposes a piece of gameplay state and behavior to Iris | Did a non-actor/non-component object register the fragments it needs? |
| Replication bridge | Boundary managing gameplay instances, net-object lifetime, protocols, and lookup | Did registration, lookup, or teardown fail before packet work? |

A handle is not a durable identity and a replication protocol is not a database schema. Both belong to the running networked world and the compatible artifacts participating in it.

## Filtering and Prioritization

Filtering and prioritization answer different questions:

- **Filtering:** may this connection receive this net object now? Inputs can include connection identity, ownership, world partitioning, or project-defined interest state.
- **Prioritization:** among eligible changed objects, which work should consume the available send opportunity first?

After registration, gameplay can use the replication-system API associated with a handle to set connection filters and priorities. Treat those settings as a query plan with invalidation rules. When an actor changes owner, enters a different spatial region, becomes dormant, wakes, or is destroyed, every cached eligibility assumption must remain correct.

A priority increase cannot create bandwidth. It moves work ahead of other work. Measure the objects delayed as well as the object accelerated, and inspect visible correction or starvation at the tail rather than only average send rate.

## Migration From Generic Replication

Use a compatibility inventory before enabling Iris for a representative build:

1. Inventory replicated actors, components, plain `UObject` subobjects, properties, RPCs, Fast Arrays, custom `NetSerialize` structs, ownership changes, dormancy transitions, and replay/test tooling.
2. Enable registered subobject lists where required. The retained migration example uses:

   ```cpp
   bReplicateUsingRegisteredSubObjectList = true;
   ```

3. Register Iris replication fragments for replicated objects that are neither actors nor actor components.
4. Confirm each custom `NetSerialize` type has an Iris serializer. Only use the reflection-serialization allow-list after the struct has been explicitly vetted; suppressing a descriptor warning is not a compatibility test.
5. Verify push-model dirtiness. Where push is absent, document the fallback polling behavior and `NetUpdateFrequency` consequence.
6. Re-run property conditions, RepNotify effects, RPC delivery, object creation/destruction, ownership transfer, dormancy wake-up, seamless/non-seamless travel, reconnect, and replay lanes.
7. Compare correctness and cost against the recorded generic-replication baseline before widening scope.

Keep rollback possible at the artifact/configuration level. Do not configure Replication Graph as an Iris fallback on the same active network driver; it is an alternative path that needs its own run.

## Replication Graph Architecture

Replication Graph replaces repeated broad actor-by-connection gathering with persistent nodes that maintain reusable actor lists across frames. A project can route actors into nodes representing stable semantics such as:

- always relevant to every connection;
- relevant only to an owning connection;
- spatially organized actors;
- dormancy-aware actors; and
- game-specific roles or zones whose interest changes can be updated incrementally.

The documented configuration form assigns a project replication driver to a network-driver section:

```ini
[/Script/OnlineSubsystemUtils.IpNetDriver]
ReplicationDriverClassName="/Script/ProjectName.ClassName"
```

Replace both placeholders with actual reflected project types and verify the resolved driver at runtime. Epic also documents binding through a delegate when the choice must be made in code. The source's configuration example excludes console split-screen builds; do not extrapolate that example into untested platform support.

Persistent does not mean static. Actor spawn, destruction, movement between cells, ownership transfer, dormancy, streaming, and connection teardown must update the correct nodes. A stale node list can save CPU while producing the wrong game.

## Iris and Replication Graph Are Alternatives

The UE 5.8 migration source is unambiguous: one network driver selects **Iris or Replication Graph, never both**. Their interest-management concepts can sound composable—graph nodes on one side, filters/prioritizers on the other—but they execute in alternative replication systems.

When moving a Replication Graph project to Iris:

| Replication Graph responsibility | Iris migration question |
|---|---|
| Put an actor in a spatial or semantic node | Which filter expresses the same per-connection eligibility? |
| Build a per-connection gathered list | Which filter and connection state reproduce that membership? |
| Bias important actors/nodes | Which prioritizer and priority inputs preserve scheduling intent? |
| Handle dormancy and always-relevant lists | Which Iris lifecycle/state rules preserve wake-up and visibility? |
| Inspect graph nodes to explain a send | Which Iris filter/prioritizer/handle diagnostics explain the decision? |

This mapping is a redesign checklist, not a one-to-one API translation. Prove behavioral equivalence with scenarios and packet evidence.

## Scaling and CPU-Cost Reasoning

Start with a deliberately simplified model:

```text
generic candidate work  ~ connections × broad actor candidates
graph candidate work    ~ graph maintenance + sum(connection gathered lists)
Iris work               ~ dirty-state/shared quantization + sum(connection filter/prioritize/send work)
```

The equations identify where to look; they do not predict a frame time. Actual cost depends on actor churn, spatial distribution, dirty frequency, property shape, serializer complexity, ownership, dormancy, packet budget, connection quality, and instrumentation overhead.

Track at least:

- authoritative server tick time and its high-percentile distribution;
- replication gather/filter/prioritize/serialize time where the active system exposes it;
- candidate, eligible, changed, deferred, and sent object counts where instrumentation makes them available;
- bytes, bunches/packets, RPC volume, and saturation by connection;
- node/filter update churn from movement, spawn/destruction, and ownership change;
- client correction frequency/magnitude and time from authoritative mutation to observation; and
- memory used by retained node lists or replicated-state copies.

Scale connections and relevant actors independently. A test that doubles actors and connections simultaneously cannot tell which dimension caused the nonlinear result.

## Lyra Trace: Identify the Active Replication Path

### Lyra trace

Lyra is a useful integration surface, not evidence that a particular UE 5.8-compatible Lyra revision uses Iris or Replication Graph by default. Trace the selected project and artifact:

1. Record engine and Lyra/project revisions, Server/Client targets, configuration, map, and experience.
2. Inspect the resolved network-driver configuration. Identify a custom Replication Graph driver if one is selected.
3. Record the Iris plugin/target state, registered-subobject setting, launch override, and resolved Iris system value. Do not infer activation from plugin presence alone.
4. Start one server and two separate clients with narrow replication/network logging. Confirm the server and clients agree on the active path and network contract.
5. Choose a representative Lyra gameplay object: its pawn, controller-owned equipment/ability state, a world pickup, or another object whose visibility and ownership can be changed deliberately.
6. Trace registration/spawn, ownership, relevancy/filter eligibility, dirtiness, prioritization, packet send, client observation, dormancy/wake if applicable, and teardown.
7. If the path is Replication Graph, identify the actor's actual nodes and per-connection gathered membership. If it is Iris, identify the live handle, fragments/state, and filter/prioritizer decisions exposed by the project's diagnostics.
8. Repeat after travel or experience transition and verify the old-world objects leave the replication system.

Label every unobservable step as a hypothesis and add instrumentation. A successful visible action does not by itself reveal which interest-management path selected it.

## Verification Exercise: Measure Relevancy Work

### Verification exercise

Build a repeatable relevancy experiment with one active replication system per run.

1. Fix the engine/project revisions, target/configuration, map/experience, server hardware, tick policy, connection count, actor population, movement script, and packet-emulation profile.
2. Define three actor cohorts: always relevant, spatially relevant, and owner-only. Include spawn, movement across an interest boundary, ownership transfer, dormancy/wake, and destruction.
3. Capture a generic-replication baseline. If the project already supports Replication Graph, capture its configured graph in a separate artifact/run. Evaluate Iris only in an explicitly Experimental, isolated migration lane.
4. For every run retain server/client commands and configuration, active network-driver proof, logs, a profiler/trace capture, per-connection traffic, and observed client state.
5. Report tick-time distribution, measured replication CPU categories, candidate/eligible/sent counts where available, bytes, correction behavior, and lifecycle correctness. Do not substitute an FPS screenshot for server evidence.
6. Change connection count while holding actor population fixed, then actor population while holding connections fixed. Repeat enough runs to expose variance.
7. Fail the exercise on an invisible relevant actor, a visible irrelevant/unauthorized actor, stale ownership, missed dormancy wake, leaked destroyed object, incompatible client, or unexplained tail regression—even if mean CPU improves.

The conclusion must name the workload and observed evidence. “System X scales better” without the test dimensions, active-path proof, and correctness checks is not a result.

## See Also

- [UE 5.8 Dedicated-Server Handbook](ue58-dedicated-server-handbook.md)
- [Authority, Replication, RPCs, Ownership, and Movement](ue58-authority-replication-rpcs.md)
- [Build, Cook, Package, and Run](ue58-build-cook-package-run.md)
- [Testing, Network Emulation, Debugging, and Profiling](ue58-network-testing-debugging-profiling.md)
