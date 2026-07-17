# Authority, Replication, RPCs, Ownership, and Movement

> Sources: Epic Games, Unreal Engine 5.8 documentation, 2026-07-17
> Raw: [Actor Network Dormancy in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/actor-network-dormancy-in-unreal-engine.md); [Multiplayer Programming Quick Start for Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/multiplayer-programming-quick-start-for-unreal-engine.md); [Networking Overview for Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/networking-overview-for-unreal-engine.md); [Replicate Actor Properties in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/replicate-actor-properties-in-unreal-engine.md); [Replicating Actor Components in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/replicating-actor-components-in-unreal-engine.md); [Replicating UObjects in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/replicating-uobjects-in-unreal-engine.md); [Using Online Beacons in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/using-online-beacons-in-unreal-engine.md); [Actor Relevancy in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/actor-relevancy-in-unreal-engine.md); [Remote Procedure Calls in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/remote-procedure-calls-in-unreal-engine.md); [Understanding Networked Movement in the Character Movement Component for Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/understanding-networked-movement-in-the-character-movement-component-for-unreal-engine.md)
> Updated: 2026-07-17

## Overview

Unreal multiplayer does not synchronize two equal worlds. The server owns the authoritative game state; each client holds a connection-specific approximation plus local presentation and, for responsive movement or actions, temporary prediction. Replicated properties communicate durable state, RPCs communicate directional events or requests, ownership determines important routing permissions, and relevance/dormancy/bandwidth decide what can be observed and when.

The core debugging question is therefore not “did the method run?” Ask where it ran, which actor and connection routed it, whether the server accepted and mutated state, which clients were eligible to receive the result, and whether a local visual response was prediction or authoritative observation.

### Sources

This synthesis uses the ten reviewed UE 5.8 overview, quick-start, property, component, subobject, dormancy, beacon, relevancy, RPC, and networked-movement records listed above. The Lyra trace is explicitly an investigation model to verify against the chosen Lyra experience; it does not claim that every Lyra action uses one identical network path.

### Raw

The `Raw` metadata line is the exact manifest-assigned evidence boundary in deterministic title/path order.

## Backend Lens: Authority Is More Than Database Ownership

### Backend lens

Calling the server a “system of record” is useful but incomplete. A database owns committed facts; an authoritative match server also owns time, simulation order, collision, movement constraints, cooldowns, damage, spawning, and the set of connection-specific views emitted during each network update.

| Familiar backend idea | Unreal concept | Where the analogy breaks |
|---|---|---|
| Single writer | Server authority | The writer advances continuously by tick and may correct optimistic clients. |
| Capability or route | Actor ownership | It is an engine connection relationship, not user identity or business authorization. |
| Materialized view | Replicated properties | It is lossy in time and filtered per connection, not a transactional snapshot. |
| Command message | Server RPC | The actor, caller, ownership, role, and connection must make the route valid. |
| Cache invalidation | RepNotify / correction | Observation happens after network delivery and can coalesce intermediate state. |
| Query planning | Relevancy, priority, dormancy | The plan is repeatedly evaluated under a frame and bandwidth budget. |

The safe design is command in, validation and mutation on authority, replicated result out. A client can predict presentation; it cannot turn that prediction into truth by reporting the desired outcome.

## Replication Flow Illustration

```mermaid
flowchart LR
  IN["Local input"] --> AP["Owning client: autonomous proxy"]
  AP -->|"predict immediately"| PRED["Predicted local state"]
  PRED -->|"presentation only"| FX["Cosmetic client-only effects"]
  AP -->|"movement input or Server RPC"| VAL["Server routing + validation"]
  VAL -->|"accepted command"| AUTH["Authoritative mutation"]
  VAL -.->|"rejected command"| REJ["No authoritative change"]
  AUTH --> REP["Replicated authoritative state"]
  REP -->|"acknowledgement / correction"| AP
  REP -->|"connection-relevant view"| SIM["Other clients: simulated proxies"]
  REP -->|"confirmed presentation cue"| FX
  REJ -->|"correction to last valid state"| AP
```

The cosmetic branch may begin before a round trip, but it must not be treated as authoritative evidence. The durable proof is a server-side accepted mutation followed by the expected acknowledgement/correction and eligible remote observation.

## Server Authority, Roles, and Proxies

The server owns the true gameplay state. On a client, a locally controlled replicated pawn is commonly viewed as an autonomous proxy: it can collect input and predict responsive behavior while awaiting the server. Replicas controlled by other connections are simulated proxies: they present received state and interpolate or simulate within the engine's rules.

Treat role as a statement about a particular actor instance in a particular process, not a permanent label attached to the class. The same replicated actor has an authoritative instance on the server and proxy instances on clients.

The multiplayer quick-start gives two clean invariants:

- Damage handling and health mutation are restricted to authority.
- A client asks to fire through a reliable server RPC; the server performs the replicated projectile spawn.

Those invariants generalize better than copying the sample's names. The client submits intent. The server checks context, creates or changes authoritative objects, and replication distributes the result.

## Actor Ownership and Connection Routing

Actor ownership links an actor through its owning chain to a player connection. It answers routing questions such as which client can legitimately send an owning-actor request and which connection should receive owner-targeted state or a client RPC. It does not prove that the human is entitled to an item, that a request is well formed, or that the action is legal in the current match.

Before relying on an RPC route, inspect:

1. **Where the actor exists.** A local-only object has no remote counterpart to receive network traffic.
2. **Whether it replicates.** A network call on the wrong object boundary cannot substitute for a replicated actor/channel relationship.
3. **Who owns it now.** Ownership can change, and the caller's connection must match the intended route.
4. **Which direction is requested.** Client-to-server, server-to-owning-client, and server fan-out have different execution contexts.
5. **Whether the target connection is ready.** Creation and reference mapping can arrive after some other local work.

Online beacons demonstrate that routing can exist outside the normal gameplay connection. A beacon client owns a separate network driver; paired beacon actors use replication after connection, and the server-side beacon remains authoritative. The host dispatches by registered host-object type. This is a lightweight control exchange, not evidence that a gameplay client joined the match.

## Replicated Properties and Conditions

A C++ property participates in replication only after both declaration and lifetime registration: it needs the replication property marker and registration through `GetLifetimeReplicatedProps`. `ReplicatedUsing` associates delivery with an `OnRep` callback so a client can react when synchronized state arrives.

Use properties for state a late or newly relevant observer must learn. Use the callback to update client presentation from the received value, not to recreate the server's authority decision.

Important constraints from the UE 5.8 record:

- Lifetime registration is permanent for that object. Conditions narrow delivery beyond the normal changed-value check; they do not repeatedly add and remove the property definition.
- Custom active overrides are per actor, not per connection. A decision that depends on one connection must not be hidden inside a per-actor override.
- The authoritative server assigns the network identity used for replicated object references and distributes the mapping to clients.
- A RepNotify can carry the state change and the client reaction without a second notification RPC, as the health quick-start demonstrates.

Model a replicated property as eventual observation. A client may miss intermediate values and later receive the current state; code should care about the state transition it can actually observe, not assume a transaction log.

## Remote Procedure Calls

RPCs send directional behavior across an established engine networking route. They complement replicated state; they do not replace it.

| Direction | Intended use | Authority rule | Typical failure question |
|---|---|---|---|
| Server RPC | Owning client requests an action | Server validates and performs any authoritative mutation | Did the caller own a valid replicated route, and did the server accept it? |
| Client RPC | Server addresses an owning client | Server chooses the owning connection | Did the actor resolve to the intended connection at call time? |
| Server-originated multicast | Server fans out a transient event | Server initiates the authoritative fan-out | Were the intended client instances relevant and connected, and is durable state also represented? |
| Local call | Same-process logic or presentation | No network crossing | Was a local effect mistaken for remote execution? |

Reliability is a delivery choice within a live network route, not a substitute for state, validation, or reconnect recovery. Reliable traffic can also increase pressure when overused; an ended connection cannot deliver an unlimited promise. Repeated, supersedable signals are candidates for state replication or an intentionally loss-tolerant path. Critical lasting outcomes should be recoverable from replicated authoritative state.

The quick-start's reliable fire request is safe only because the server performs the replicated projectile spawn. A client-created projectile or client-written health value would invert the trust boundary.

## Subobjects and Components

Components are not networked automatically. A replicated owning actor can carry a component's properties, subobjects, and RPCs after the component is enabled for replication.

- **Static components** exist as part of the actor construction on both sides; their replicated state still depends on the owning actor and component replication settings.
- **Dynamic replicated components** are created by server gameplay, and their creation/removal propagates. A component created only by a client remains local.
- **Component subobjects** are considered only after the component reaches that connection. Excluding the component prevents its subobjects from arriving.
- **Bandwidth cost** grows with component identifiers, class information, and deletion bookkeeping. Do not split state into replicated components without measuring the lifecycle and wire cost.

Plain UObjects can replicate as actor subobjects. A dynamic subobject becomes usable on a client only after the server-created object and its network reference are created and mapped there. The registered-subobjects list replaces per-subobject virtual replication calls with an explicitly maintained collection.

Lifecycle correctness matters:

1. Register the server-owned subobject through the supported owning actor/component path.
2. Do not use a replicated reference on the client before it resolves.
3. Remove a registered subobject before destroying it; leaving its raw pointer in the list can crash after garbage collection.
4. For Iris, non-actor/non-component UObject replication requires the registered list and replication-fragment registration. The older virtual `ReplicateSubobjects` route is deprecated for this boundary.

## Relevancy, Priority, Dormancy, and Bandwidth

Replication is a budgeted per-connection selection process. Four controls answer different questions:

- **Relevancy:** should this connection consider the actor at all, based on the active replication system and project rules?
- **Priority/frequency:** among eligible work, what should receive limited network-update time and bandwidth first?
- **Dormancy:** can an inactive replicated actor be excluded from repeated change consideration until it wakes or is flushed?
- **Conditions:** if the actor/property is being considered, is this property's delivery eligible for the connection or state?

Dormancy reduces server work by excluding inactive replicated actors from per-connection change checks. It also introduces a correctness obligation: wake or flush before changing replicated state. A change made while dormant can remain undetected.

Use the methods according to the source-recorded intent:

- `FlushNetDormancy` schedules at least one relevant update and normally preserves the dormancy mode; an initially dormant actor becomes fully dormant.
- `ForceNetUpdate` also flushes dormancy and guarantees consideration on the next network update, which suits a one-frame change.
- A persistent stream of mutations is not dormant behavior; wake the actor instead of forcing every frame.

An optimization that removes the only delivery path is a correctness bug. Measure CPU and bandwidth before and after, then verify the final state on every relevant connection.

## Character Movement Prediction and Correction

Movement makes latency visible. Waiting one round trip before moving the local pawn feels unresponsive, so an autonomous proxy predicts from local input. The server processes the authoritative movement history; acknowledgements confirm accepted work, and corrections move the client back toward server truth. The client can then continue from the corrected basis with inputs that remain unacknowledged.

A useful conceptual trace is:

```text
input sample -> local prediction -> send movement data -> server simulation
             -> acknowledgement or correction -> client reconciliation
             -> simulated-proxy observation on other clients
```

Do not implement game rules by trusting the predicted transform. Damage range, pickups, cooldowns, and collision-sensitive outcomes should be evaluated from authoritative context. Cosmetic camera motion, animation anticipation, and other local-only effects can follow prediction as long as correction remains tolerable.

When investigating movement, distinguish:

- input delay before local prediction;
- time until the server receives and simulates input;
- correction magnitude and frequency on the owning client;
- interpolation or late observation on simulated proxies;
- collision/map differences caused by mismatched builds or cooked content.

Prediction hides latency; it does not remove latency or authority.

## Execution Order and Eventual Observation

Replication is not a distributed transaction across all actors and clients. A server mutation, an RPC, a property update, object creation, and an `OnRep` callback can become observable at different times because routing, relevance, channel/object readiness, and network conditions differ.

Design for these invariants:

- The server's own mutation order is authoritative, but clients observe only what their connection receives.
- A replicated reference can arrive only when the referenced object is mapped; client code must tolerate a temporarily unresolved dependency.
- RepNotify responds to the value delivered on that client. Do not assume every intermediate server value produced a separate callback.
- Do not infer a global order across different actors, properties, and RPC paths. Put a required dependency into one authoritative state model or add an explicit sequence/state gate.
- A late relevant client should reconstruct current truth from replicated state rather than requiring an old transient RPC.

This is why “RPC sent” is weak evidence. Strong evidence pairs a server mutation or rejection with the eventual owner correction and remote replicated view.

## Validation and Security Boundaries

Network ownership is routing capability, not trust. Validate a client request against server-known state before mutation:

- actor identity and current owner/connection;
- match phase and player lifecycle;
- rate, cooldown, resource, and inventory constraints;
- server-known position, range, collision, and line-of-sight rules where applicable;
- input values, bounds, enum/object references, and creation state;
- replay/duplicate behavior and idempotence where repeated requests matter.

Rejecting an invalid command means no authoritative mutation. The client may still need a correction or explicit presentation response so prediction does not remain visually stuck.

Keep identity, session admission, and durable authorization outside the assumption that a gameplay connection is sufficient. Online beacons can require separate authentication policy and listen-port planning; sharing an address and port with another server can route packets ambiguously, so deployment must make that choice explicit.

Never let a client report final health, damage, projectile spawn, match result, or durable reward as truth. Accept intent, recompute the outcome on authority, replicate the result, and persist only validated outcomes across the service boundary.

## Lyra Trace: One Predicted Gameplay Action

### Lyra trace

Use this representative trace to inspect one movement- or ability-like Lyra action. Lyra evolves with engine releases, so confirm the actual classes, ability policy, and experience plugins in the UE 5.8-compatible project described by the [handbook](ue58-dedicated-server-handbook.md).

1. The active Lyra experience supplies the pawn and gameplay-feature set for the loaded map.
2. Local input reaches the owning client's pawn/ability path. The autonomous proxy may begin movement, animation, camera response, or another permitted cosmetic prediction.
3. The client sends movement data or an owning-actor Server RPC that represents intent; it does not submit the final authoritative result.
4. The server resolves ownership and current state, validates the request, and either rejects it or applies the authoritative movement/gameplay mutation.
5. Replicated properties, a server-created actor/subobject, or a server-originated event carries the result to eligible connections.
6. The owning client receives acknowledgement/correction and reconciles any prediction. A second client sees the action through its simulated or replicated view.
7. Client-only effects remain presentation. If they start speculatively, a rejection path must cancel or reconcile them.

Instrument each boundary separately. If the second client sees the action but the owner corrects sharply, investigate prediction inputs and server simulation. If neither client sees it and the server never mutates, investigate ownership/routing/validation before replication tuning.

## Verification Exercise: Prediction Under Loss

### Verification exercise

Run a Server plus two-client lane with a supported local network-emulation mechanism. Record the exact setting rather than using “bad network” as a label. Begin with a clean baseline, then add bounded latency and packet loss; increase only one dimension at a time.

Evidence checklist:

- [ ] **Topology:** server, owning Client A, observing Client B, target/platform/configuration, map, and active game mode/experience.
- [ ] **Baseline:** one action with no intentional emulation, including server acceptance, owner observation, and simulated-proxy observation.
- [ ] **Emulation:** exact latency/loss configuration, where it was applied, and proof that the setting was active.
- [ ] **Prediction:** timestamp or capture showing Client A's immediate local response before authoritative acknowledgement.
- [ ] **Authority:** server evidence for received input/request, validation outcome, and resulting mutation or rejection.
- [ ] **Correction:** magnitude/visible behavior and timing of acknowledgement or correction on Client A.
- [ ] **Remote view:** timing and state observed by Client B; distinguish a replicated result from a client-local effect.
- [ ] **Recovery:** final converged state after the impairment and behavior after the emulation setting is removed.

Repeat with one deliberately invalid request or server-side rejection path. The expected lesson is not “no visual error.” It is that local responsiveness can diverge temporarily while the server remains decisive and clients eventually reconcile to the valid state.

## Common Backend Misreadings

| Misreading | Correct model | Diagnostic consequence |
|---|---|---|
| “The owner is the authority.” | Ownership routes a connection; the server instance remains authoritative. | Check both owner chain and server role. |
| “Reliable means durable.” | Reliability applies to delivery on a live networking route; replicated state and persistence solve different problems. | Recover lasting truth from state, not an old RPC. |
| “RepNotify is a subscriber event log.” | It reacts to a value observed on one client and may not expose every intermediate server value. | Make callbacks idempotent for the observed transition. |
| “A client transform is a trusted write.” | Movement may be predicted locally but is reconciled to server simulation. | Validate gameplay outcomes from authoritative context. |
| “Dormant means immutable.” | Dormancy is a replication optimization; state can change only if the actor is woken/flushed correctly. | Inspect wake order before blaming packet loss. |
| “Every replicated object exists immediately.” | Dynamic objects and references require server creation and client mapping. | Handle unresolved references and lifecycle ordering. |
| “A beacon is a gameplay join.” | A beacon uses a separate lightweight connection/driver and authoritative paired actors. | Prove the later gameplay connection separately. |
| “More components are free organization.” | Replicated components add identity/class/deletion overhead. | Measure component granularity and bandwidth. |
| “A local effect proves the action.” | Prediction and cosmetics can run without authoritative acceptance. | Pair client capture with server mutation and remote observation. |

## See Also

- [UE 5.8 Dedicated-Server Handbook](ue58-dedicated-server-handbook.md)
- [Build, Cook, Package, and Run](ue58-build-cook-package-run.md)
