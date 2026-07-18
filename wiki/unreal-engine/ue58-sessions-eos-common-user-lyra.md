# Sessions, EOS, Common User, and Lyra in Unreal Engine 5.8

> Sources: Epic Games, Unreal Engine 5.8 documentation, 2026-07-17
> Raw: [Common User Plugin in Unreal Engine for Lyra Sample Game | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/common-user-plugin-in-unreal-engine-for-lyra-sample-game.md); [Overview of Online Services in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/overview-of-online-services-in-unreal-engine.md); [Travelling in Multiplayer in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/travelling-in-multiplayer-in-unreal-engine.md); [Using Lyra With Epic Online Services in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community](../../raw/unreal-engine/ue58-dedicated-server/using-lyra-with-epic-online-services-in-unreal-engine.md)
> Updated: 2026-07-17

## Overview

Getting a player into a dedicated match is a chain of asynchronous boundaries: identify a local user, authenticate with a provider, check privileges, create or discover a session/lobby, resolve a reachable server address, establish an Unreal gameplay connection, travel to the authoritative world, and activate the intended experience. A failure at one boundary must not be mislabeled as another.

Common User and Common Session give Lyra game-oriented flows over lower-level online-provider interfaces. Epic Online Services (EOS) can provide identity and online capabilities when configured. Neither a successful login nor a session row creates a dedicated-server fleet, makes a port reachable, persists authoritative match results, or proves that gameplay networking connected.

### Sources

The evidence boundary is the four reviewed UE 5.8 records listed above: multiplayer travel, Common User/Common Session, the Online Services abstraction, and Lyra's EOS setup. Status qualifications are material: Common User's integration with the Online Services interface is **Experimental**; the Online Services plugin is **Beta**, is not the Common User default backend, has not been validated in shipping titles according to the retained record, and carries shipping caution.

### Raw

The `Raw` metadata line is the exact manifest-assigned source set. Examples below retain placeholders and deliberately omit developer-portal values.

## Backend Lens: Control Plane Versus Gameplay Data Plane

### Backend lens

The control plane decides **who may join which process and how to reach it**. The gameplay data plane carries player commands and replicated authoritative state after the network connection exists.

| Plane / boundary | Typical responsibility | What success does not prove |
|---|---|---|
| Local-user initialization | Controller pairing, local profile, platform identity, online login, privileges | That a match exists or a socket connected |
| Identity provider | Authenticate an account and return provider identity/authorization state | That a gameplay command is valid |
| Session/lobby metadata | Advertise/search/join a match record and associated attributes | That capacity is allocated or the advertised endpoint is reachable |
| Address resolution | Turn the selected match into a connectable address/route | That Unreal completed its handshake or map travel |
| UE gameplay connection | Establish the client-server network path and exchange gameplay traffic | That results are durable outside the match process |
| Persistence | Store account progression, inventory, entitlements, or match results | That in-memory replicated world state is itself durable |

Treat every transition as an asynchronous state machine with a request identity, deadline, terminal result, cancellation policy, and observable correlation. A “Join” button that starts three overlapping requests without those properties is an incident generator.

## Login-to-Match Illustration

```mermaid
flowchart LR
  subgraph Player["Player process"]
    UI["Lyra frontend"]
    CU["Common User: local user + login + privileges"]
    CS["Common Session: create / search / join"]
    CL["UE client gameplay connection"]
  end

  subgraph Control["External control plane"]
    IDP["Identity provider"]
    META["Matchmaking / session or lobby metadata"]
    ALLOC["Fleet allocator / match placement"]
    RES["Connection-address resolution"]
  end

  subgraph Data["Gameplay data plane"]
    SV["Authoritative UE dedicated server"]
    REP["RPC/input routing + replicated world state"]
  end

  STORE["External durable persistence"]

  UI -->|"initialize local user"| CU
  CU -->|"authenticate / check privileges"| IDP
  UI -->|"host, search, or join request"| CS
  CS -->|"session/lobby metadata"| META
  META -->|"placement request: external design"| ALLOC
  ALLOC -->|"registered endpoint"| META
  META -->|"selected match identity"| RES
  RES -->|"resolved reachable address"| CL
  CL -->|"UE gameplay connection"| SV
  SV -->|"authoritative gameplay traffic"| REP
  REP -->|"replicated view"| CL
  SV -->|"validated service integration"| STORE
```

The allocator and durable store are explicit external boundaries. A particular product may combine services, but the responsibilities and evidence remain separate.

## Identity and Authentication

Common User initialization can include platform identity, controller pairing, local profile choice, online login, privilege checks, and the final ready state. Keep those stages visible:

1. Assign the input/controller to the intended local player.
2. Resolve the platform/local identity required for the chosen provider.
3. Start provider authentication and retain the asynchronous operation's identity.
4. Handle success, user cancellation, timeout, provider error, and privilege denial as different terminal results.
5. Only expose profile-bound or online actions after the user reaches the required initialization state.

Authentication answers “which provider identity is this?” It does not grant a client authority over position, inventory, score, or another player's objects. The dedicated server and any trusted backend integration must validate commands and service-side results independently.

Multi-local-player tests need separate controller/user state. Multi-process online tests need distinct test identities where the provider requires them. Reusing one development identity across concurrent instances can test account-conflict behavior by accident rather than the intended multiplayer path.

## Sessions and Lobbies

`UCommonSessionSubsystem` offers game-oriented create, search, join, and host operations over sessions or lobbies before Unreal gameplay networking connects the instances. Model the selected record as a control-plane lease, not the match itself.

Useful metadata can describe a match identity, build/protocol compatibility, map/mode or experience, capacity, join policy, region, and an opaque routing reference. The exact schema and authoritative owner are product decisions. Do not trust client-authored metadata for security-sensitive decisions.

Separate these events in logs and UI:

- create/advertise requested and accepted;
- search requested, completed, and filtered;
- join metadata accepted;
- endpoint/address resolved;
- gameplay connection attempted and established;
- authoritative map/experience reached; and
- session membership removed or destroyed.

A session search result can become stale between discovery and connection. Recovery may require refresh, reallocation, or returning to search; blind repeated connection attempts to the same expired endpoint are not recovery.

## Online Services Abstraction

The Online Services interfaces provide a common API over configured providers. Remote operations return asynchronous handles because completion time is unpredictable. A completion callback receives a result-or-error value for success, error, timeout, or another terminal state. Event registrations return delegate handles whose lifetime must be retained until explicit unbinding or owner destruction.

The provider selection shape retained by the source is:

```ini
[OnlineServices]
DefaultServices=<DEFAULT_PLATFORM_IDENTIFIER>
```

The placeholder is intentional. Resolve the actual provider from private, environment-appropriate configuration and record only non-sensitive evidence in published runbooks.

UE 5.8's retained guidance distinguishes the two generations:

| Interface family | UE 5.8 guidance in this corpus | Project decision |
|---|---|---|
| Online Subsystem | Documented choice for a near-term release; Common User defaults to its v1 path | Validate the chosen platform/provider implementation and release requirements |
| Online Services | Future-facing/custom-backend direction; **Beta**, shipping caution, and not validated in shipping titles in the retained record | Opt in deliberately, keep fallback/migration scope explicit, and test every required interface/provider/platform |

A common interface reduces provider coupling in game code; it does not make provider semantics, quotas, error codes, certification, or account policies identical.

## Common User

Common User layers game concepts over the lower-level provider APIs. Its major Lyra-facing responsibilities are:

- `UCommonUserSubsystem`: local-user identity, authentication, privilege checks, controller/profile association, and initialization state;
- `UCommonSessionSubsystem`: session/lobby create, search, join, and host operations; and
- game-facing callbacks/state that allow a frontend to present progress, cancellation, and errors without embedding one provider's calls everywhere.

Common User defaults to Online Subsystem v1. The documented opt-in to Online Services v2 is:

```ini
[/Script/Engine.OnlineEngineInterface]
bUseOnlineServicesV2=true
```

That switch changes the backend interface path; it is not a production-readiness flag. Keep the Online Services Beta warning, provider configuration, build target, and tested interface set beside it.

For initialization, use a monotonic state machine. Late callbacks from an earlier login attempt must not overwrite a newer user selection. On logout, unbind provider events, cancel or ignore obsolete operations, clear session intent, and return UI state to a known boundary.

## Epic Online Services

The retained Lyra EOS workflow requires source-built Unreal Engine, a compatible Lyra project, an EOS product/sandbox/deployment, a client policy, portal-assigned configuration, and Epic Account Services only when that authentication route is used. Those are development prerequisites, not values to publish here.

The documented launch selector is:

```text
-game -customconfig=EOS
```

`-customconfig=EOS` selects Lyra's private custom configuration. It does not create the EOS product, grant permissions, or prove that the loaded values belong to the intended sandbox/deployment. Capture a redacted configuration identity and environment name, not credentials.

Epic's test workflow uses its development authentication tooling, distinct player credentials, the EOS custom configuration, and multiple game instances. Complete editor validation before packaging the `LyraGameEOS` target. A packaged sample remains a development base: store/platform approval, brand requirements, account policy, security review, and publishing processes are still external gates.

## Lyra Login, Session, Travel, and Experience Flow

A defensible Lyra flow is a sequence of independently observable transitions:

1. **Frontend ready.** The intended frontend map and UI policy load in the client artifact.
2. **User initialization.** Common User associates the local player/controller, authenticates through the selected provider, checks required privileges, and reports a terminal ready or error state.
3. **Host/search/join.** Common Session starts one operation with recorded parameters and receives one terminal result.
4. **Match placement.** For a dedicated service, external allocation and registration make a compatible server endpoint available. The retained Common User source does not supply a production fleet allocator.
5. **Address resolution.** The selected session/lobby result resolves to the address or provider route the client can use.
6. **Gameplay connection.** The UE client initiates its network connection. Only the network handshake and server acceptance prove this transition.
7. **Travel.** A client-side `APlayerController::ClientTravel` can join another server. On an authority, `UWorld::ServerTravel` moves the world and directs connected clients to follow.
8. **Experience activation.** The authoritative map/game mode and selected Lyra experience activate their required gameplay-feature plugins. Capture server-side evidence.
9. **Match completion.** The authority validates the result, sends any service-bound output through a trusted integration, and removes/destroys session state according to product policy.

Seamless travel avoids blocking the server by moving through a transition map and requires the game mode's seamless-travel setting. Non-seamless travel disconnects and reconnects clients around the map change. Test both if the product can exercise both.

## What Remains Outside Unreal

Unreal supplies gameplay networking, travel, online abstractions, and sample integration points. A production service still needs separately owned capabilities:

| External capability | Required decision/evidence |
|---|---|
| Identity/provider tenancy | Account lifecycle, environment isolation, policy, recovery, platform linking, and provider configuration |
| Matchmaking policy | Skill/latency/party rules, queue fairness, cancellation, backfill, and overload behavior |
| Fleet allocation | Start/claim/release a compatible server process and publish only a ready endpoint |
| Address and network edge | Public/private routing, NAT/relay policy, firewall exposure, region, and transport selection |
| Durable player data | Schema, concurrency, idempotency, authorization, retention, migrations, and failure recovery |
| Secrets/configuration delivery | Environment-scoped storage, rotation, least privilege, audit, and redaction |
| Operations | Metrics, logs, traces, alerting, deployment, autoscaling, incident response, and cost controls |

Some providers offer products in several rows. Product availability does not collapse the architecture: keep ownership, failure mode, and evidence distinct.

## Failure States and Recovery

| Boundary | Observable failure | Safe recovery question |
|---|---|---|
| Local user | Wrong controller/profile, user cancelled, initialization superseded | Can the UI return to selection without accepting a late callback? |
| Identity/provider | Offline, timeout, invalid environment, account restriction | Is retry allowed, bounded, and distinguishable from a terminal policy denial? |
| Privilege | Multiplayer or communication privilege denied | Can the UI explain the blocked capability without entering session flow? |
| Create/advertise | Duplicate request, quota/provider failure, host cancellation | Is cleanup idempotent, and can an orphaned record be detected? |
| Search | Empty, timeout, partial/stale results | Can the player refresh or change criteria without joining an obsolete result? |
| Join metadata | Full, closed, incompatible build, membership rejected | Does recovery choose a new match rather than loop on the same result? |
| Address resolution | Missing, expired, private-only, wrong transport | Can allocation/session ownership refresh the route and retire the bad endpoint? |
| UE connection | Refused, timeout, incompatible network contract, server no longer ready | Are control-plane success and gameplay connection failure logged separately? |
| Travel/experience | Wrong map, transition failure, missing cooked plugin/content | Can the client leave cleanly while the server preserves authoritative diagnostics? |
| Persistence | Validated result write times out or conflicts | Is the operation idempotent and recoverable without granting the client authority? |

Never promise automatic recovery that the project has not implemented. Record retry limits, backoff, cancellation, and the state that owns cleanup.

## Lyra Trace: Frontend to Dedicated Server

### Lyra trace

Use one correlation identifier in project logs, while keeping provider-sensitive data redacted:

1. Record the client artifact tuple, frontend map, custom configuration name, provider interface family, and non-sensitive environment label.
2. Capture Common User transitions from local-user request through identity, online login, privileges, and ready/error. Include operation identity and terminal classification.
3. Capture the Common Session host/search/join request, selected result identity, compatibility attributes, and terminal result.
4. On the service side, correlate allocation, server artifact, requested map/experience, listener/transport, readiness, and endpoint registration. These are external steps unless project code supplies them.
5. Record address resolution separately from the UE connection attempt.
6. Capture client connection state and the dedicated server's accepted connection/player-controller creation. A session membership callback alone is insufficient.
7. On travel, record the source/destination, seamless or non-seamless path, server world transition, client arrival, and old-world teardown.
8. Capture authoritative experience activation and one server-resolved gameplay action observed by both clients.
9. End the match, persist only a validated result through the trusted boundary, remove session membership, release allocation, and classify every process exit.

The trace passes only if each arrow can be assigned to the control plane, gameplay data plane, or external persistence boundary and has evidence from the process that owns it.

## Verification Exercise: Session Failure Matrix

### Verification exercise

Create a matrix from observed runs rather than expected UI copy:

| Injection | Expected owning layer | Required evidence | Recovery assertion |
|---|---|---|---|
| User cancels login | Common User/frontend | Initialization state and ignored/cancelled operation | No session request begins |
| Provider unavailable or times out | Provider adapter | Terminal result, duration, bounded retry decision | UI remains usable; no infinite spinner |
| Privilege denied | Common User | Exact capability classification without sensitive payload | Search/join disabled or redirected deliberately |
| Search result expires | Session/match control plane | Selected result and failed refresh/join | Stale result retired; new search is possible |
| Allocated process never becomes ready | Fleet control plane | Artifact, allocation deadline, readiness evidence | Endpoint is never advertised or is withdrawn |
| Endpoint resolves but port is unreachable | Address/network edge | Resolved route plus client/server network logs | Gameplay failure is not reported as login failure |
| Server fills before connection | Session/server admission | Membership/capacity timestamps and server rejection | Player receives a terminal outcome or new placement |
| Travel content is missing | Artifact/travel | Server/client logs and cook identity | Match is quarantined; client exits cleanly |
| Result store times out | Persistence integration | Idempotency key/reference, server-side retry state, no sensitive data | Client cannot forge completion or duplicate reward |

For every row retain commands/configuration with private values redacted, client and server logs, control-plane events, timestamps/correlation, the observed UI state, cleanup evidence, and a conclusion. Run at least one recovery after the original request has been superseded to prove late callbacks cannot corrupt the new state.

## Security and Secret Handling

Treat the client as untrusted even after provider login. Provider identity can help bind a connection to an account, but only the authoritative server may resolve gameplay outcomes, and only a trusted service path should write durable results.

- Keep portal-assigned values and signing/private material in environment-scoped secret storage; do not commit them to Markdown, default configuration, screenshots, logs, crash dumps, or client-visible analytics.
- Publish placeholders, redacted environment identifiers, and configuration schemas—not copied developer-portal pages.
- Give client policies and server integrations the smallest required permissions, separate development/staging/production tenancy, and rotate material through an audited process.
- Redact authentication tokens, account recovery data, and provider payloads from logs. Use a project-issued correlation identifier instead.
- Validate session attributes, build compatibility, capacity, join authorization, gameplay commands, and result writes at their authoritative boundaries.
- Make replay, retry, duplicate callback, and reconnect behavior idempotent where the external operation can be repeated.
- Threat-model enumeration, session spoofing, address leakage, denial of service, compromised clients, and a malicious or stale server process separately.

The sample EOS setup is not a security architecture or production approval. Complete provider, platform, publisher, privacy, and operational review for the intended release.

## See Also

- [UE 5.8 Dedicated-Server Handbook](ue58-dedicated-server-handbook.md)
- [Authority, Replication, RPCs, Ownership, and Movement](ue58-authority-replication-rpcs.md)
- [Build, Cook, Package, and Run](ue58-build-cook-package-run.md)
- [Deployment, Operations, Replays, and Security](ue58-deployment-operations-replays-security.md)
