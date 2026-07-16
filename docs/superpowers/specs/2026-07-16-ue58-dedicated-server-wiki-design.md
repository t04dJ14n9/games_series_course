# Unreal Engine 5.8 Dedicated-Server Wiki Design

**Date:** 2026-07-16

**Status:** Concept approved by the user; written specification awaiting review

## Objective

Build a comprehensive, first-party Unreal Engine 5.8 knowledge corpus for a
traditional internet-backend developer moving into authoritative game-server
development. The result must make Epic's documentation practical to study,
connect it to the existing Lyra and GAMES-series learning paths, and preserve a
deterministic record of what was covered.

## Audience and Learning Outcome

The primary reader already understands services, databases, APIs,
observability, deployment, and distributed systems, but is new to engine
lifecycle, frame-based simulation, authority, replication, prediction,
correction, and session orchestration.

After following the corpus, the reader should be able to:

- build, cook, package, launch, and connect to an Unreal dedicated server;
- explain authority, ownership, relevancy, RPC direction, replicated state, and
  movement correction in backend terms;
- choose between the legacy replication system, Iris, and Replication Graph
  without treating experimental features as production defaults;
- trace Lyra's path from login and session creation to gameplay travel;
- test under multiple clients, latency, packet loss, reconnects, and failures;
- profile replication and distinguish engine networking from external backend
  services such as identity, matchmaking, persistence, and fleet management;
- create a credible macOS development workflow while recording Linux,
  Windows, console, CUDA, or other hardware-only checks as explicit external
  verification gates.

## Source Authority and Version Rules

Only public, first-party Epic Games material is authoritative:

- `dev.epicgames.com/documentation/`
- directly linked public Epic documentation needed to understand a selected
  page, including Lyra, Common User, Online Services, and Epic Online Services
  material;
- public Epic sample or source references when an official documentation page
  names them as part of the workflow.

The canonical version is Unreal Engine 5.8. A page is accepted when its URL,
page metadata, version selector, or visible content establishes UE 5.8. A
version-neutral prerequisite can be accepted only when a 5.8 page directly
depends on it and the manifest records that exception. If a required page is
unavailable in 5.8, the corpus records the gap rather than silently substituting
an older page.

Search results, forum posts, community tutorials, mirrors, and generated
summaries are discovery aids only. They are not authoritative sources and are
not ingested as source records.

## Comprehensive Scope

Discovery begins at Epic's UE 5.8 **Networking and Multiplayer** index and
recursively covers every documentation page assigned to its nine categories:

1. Basics
2. Managing Sessions
3. Network Multiplayer Programming
4. Iris Replication System
5. Replication Graph
6. Replay System
7. Deploying Multiplayer Games
8. Debugging and Optimization
9. Tutorials and Examples

The corpus also includes the directly required official prerequisites for:

- source-engine builds and target rules;
- dedicated-server project setup;
- build, cook, stage, package, and launch workflows;
- client/server maps, command lines, configuration, and ports;
- Lyra Starter Game architecture relevant to multiplayer and servers;
- Common User;
- Online Services and Epic Online Services;
- authentication, sessions, lobbies, travel, and connection flow;
- testing, network emulation, Network Insights, profiling, and replay;
- deployment concepts that Epic documents publicly.

Completeness is bounded and testable: all pages classified under the nine
official categories are required, plus one-hop prerequisites explicitly linked
by an in-scope page when they are necessary to execute or understand its
dedicated-server workflow. Deeper links are included only by an explicit
manifest decision.

## Exclusions

The following are outside the corpus:

- forums, blogs, videos, and community tutorials that are not first-party Epic
  documentation;
- editor-collaboration features such as Multi-User Replication when they do not
  describe runtime gameplay networking;
- unrelated API-reference pages discovered only through broad keyword search;
- platform-confidential or license-gated documentation;
- complete mirrors of Epic's HTML, images, CSS, JavaScript, or downloadable
  copyrighted assets;
- Epic account credentials, EOS client secrets, organization identifiers, or
  private developer-portal configuration;
- claims that a platform-specific workflow was verified when the necessary
  platform or hardware was not available.

## Storage Architecture

### Local processing cache

Retrieved pages are cached under an ignored temporary directory for extraction,
link discovery, and repeatable development. This cache can contain the fetched
page representation but is not a publication artifact and is never committed.

### Committed raw records

Each accepted page produces one immutable Markdown record below:

```text
raw/unreal-engine/ue58-dedicated-server/
```

The record follows the Karpathy wiki source convention and contains:

- official page title;
- canonical Epic URL;
- collection date;
- publication or last-update date when visible;
- UE version evidence;
- source category;
- heading outline;
- faithful technical notes;
- commands, configuration fragments, class names, and file paths needed for
  practical use;
- prerequisites and related official links;
- explicit limitations, experimental status, and platform constraints;
- the destination wiki articles that consume the record.

The record is a structured research artifact, not a verbatim website mirror.
Short quotations are used only when exact wording matters; the rest is a
faithful technical normalization with the canonical page retained as the
authority.

Record names use stable lowercase slugs derived from the canonical
documentation path. Once added, a record is not silently rewritten for a later
engine version. Material version changes create a new collection event and a
documented supersession relationship.

### Source manifest

`raw/unreal-engine/ue58-dedicated-server-source-manifest.json` is the
machine-readable inventory. Each record contains:

```json
{
  "id": "stable-slug",
  "title": "Official page title",
  "canonical_url": "https://dev.epicgames.com/...",
  "category": "Network Multiplayer Programming",
  "scope_reason": "taxonomy",
  "ue_version": "5.8",
  "version_evidence": "page selector or metadata evidence",
  "status": "ingested",
  "raw_path": "raw/unreal-engine/ue58-dedicated-server/stable-slug.md",
  "wiki_consumers": [
    "wiki/unreal-engine/ue58-authority-replication-rpcs.md"
  ],
  "discovered_from": "canonical parent URL"
}
```

Allowed `scope_reason` values are `taxonomy`, `required_prerequisite`, and
`explicit_companion`. Allowed statuses distinguish `ingested`, `excluded`,
`unavailable`, and `version_mismatch`. Exclusions and gaps remain in the
manifest so completeness is auditable.

## Wiki Article Architecture

The source records are synthesized into seven linked articles under
`wiki/unreal-engine/`:

1. **UE 5.8 Dedicated-Server Handbook**

   The entry point, mental model, prerequisites, end-to-end learning route, and
   runnable server/client milestone.

2. **Build, Cook, Package, and Run**

   Source builds, server and client targets, configuration, content cooking,
   packaging, maps, command lines, ports, and macOS-versus-deployment-platform
   boundaries.

3. **Authority, Replication, RPCs, Ownership, and Movement**

   Server authority, replicated properties, RPC rules, ownership, roles,
   relevancy, dormancy, character movement, prediction, correction, and their
   distributed-backend analogies.

4. **Iris and Replication Graph**

   Architecture, opt-in and experimental status, migration, filters,
   prioritization, scaling use cases, interoperability boundaries, and
   selection guidance.

5. **Sessions, EOS, Common User, and Lyra**

   Identity, login, sessions, lobbies, online-service abstraction, travel,
   Lyra flows, and the boundary between engine networking and internet backend
   services.

6. **Testing, Network Emulation, Debugging, and Profiling**

   Multi-client testing, packet simulation, failure injection, logs, Network
   Insights, metrics, replication debugging, and evidence collection.

7. **Deployment, Operations, Replays, and Security**

   Packaging and deployment concerns, process lifecycle, observability,
   graceful shutdown, replays, trust boundaries, abuse prevention, secrets,
   persistence, fleet orchestration, and gaps left to external infrastructure.

Every article lists its raw inputs with valid relative links and ends with
cross-links to the relevant companion articles.

## Backend-to-Game-Server Translation Layer

The articles consistently map unfamiliar engine concepts onto backend concepts
without claiming false equivalence:

| Unreal concept | Backend bridge | Important difference |
|---|---|---|
| Authoritative server | System of record | State advances continuously by ticks, not only requests |
| Replicated property | Materialized/read model | Delivery and visibility are bandwidth- and relevancy-constrained |
| RPC | Directional remote message | Ownership, execution context, and reliability rules are engine-defined |
| Actor ownership | Capability/routing relationship | It affects who may send RPCs and receive owner-only state |
| Prediction | Optimistic local execution | The server later corrects a continuously simulated client |
| Session/lobby | Control-plane coordination | It leads clients into a real-time gameplay connection |
| Replication Graph | Interest-management index | It is evaluated continuously against spatial/gameplay relevance |
| Replay | Recorded network/game state | It is tied to engine serialization and simulation semantics |

Each major section includes a "backend lens," a concrete Lyra trace, and a
small verification exercise so the result is a study guide rather than a link
catalog.

## Integration With the Existing Wiki

The implementation updates:

- `wiki/games-courses/backend-to-game-engine-learning-path.md` with the UE 5.8
  networking route and capstone links;
- `wiki/games-courses/games104-game-engine-study-guide.md` with the engine
  architecture, runtime networking, and dedicated-server bridge;
- `wiki/index.md` with all seven new articles and their source counts;
- `wiki/log.md` with append-only ingest, synthesis, and final lint entries.

Existing Lyra setup notes remain historical evidence. The new handbook links to
them where useful and corrects or supersedes them explicitly instead of
silently duplicating their content.

## Processing Flow

```text
UE 5.8 networking index
        |
        v
discover and classify official links
        |
        v
canonicalize URLs and record version evidence
        |
        v
cache pages locally and extract structured content
        |
        v
write raw records + source manifest
        |
        v
synthesize seven linked wiki articles
        |
        v
update learning paths, index, and append-only log
        |
        v
run completeness, link, immutability, and wiki lint checks
```

Discovery and synthesis are separate stages. A source must be represented in
the manifest and raw layer before its conclusions enter a wiki article.

## Failure and Change Handling

- Redirects are resolved to one canonical URL while preserving the discovered
  URL for provenance.
- Duplicate localized, query-string, or navigation variants collapse to the
  same canonical page.
- A fetch failure is retried, then retained as `unavailable` with evidence; it
  is never treated as successfully ingested.
- A page that resolves to a non-5.8 version is marked `version_mismatch`.
- Dynamic or poorly extractable pages receive a manual structured record and
  an explicit extraction note.
- Experimental, beta, deprecated, and opt-in labels are preserved prominently.
- Commands are normalized only enough to make placeholders and platform
  assumptions clear; secret values are never copied.
- Future Epic edits do not mutate the 2026-07-16 corpus invisibly. A refresh
  produces a manifest diff and a new log entry.

## Verification Contract

Completion requires deterministic evidence that:

1. every manifest URL is a unique canonical public Epic documentation URL;
2. all nine official networking categories are represented;
3. every taxonomy page is either ingested or has an explicit gap/exclusion
   record;
4. every ingested manifest item has an existing raw Markdown record;
5. every raw record appears in at least one wiki article's Raw field;
6. every wiki Raw link and internal article link resolves;
7. each article is indexed once with the correct source count;
8. `wiki/log.md` contains append-only records for ingestion, synthesis, and
   final lint;
9. raw records contain version evidence, category, source URL, and consuming
   article metadata;
10. no committed file contains full mirrored HTML/assets, local absolute paths,
    credentials, secrets, or ignored processing-cache data;
11. the handbook includes a macOS development path and clearly marks
    platform-specific external verification gates;
12. all repository and Karpathy-wiki lint tests pass.

## Acceptance Milestone

The corpus is done when a reader can begin at the handbook and complete one
evidence-backed path from source build through a dedicated server plus two
clients, then explain and inspect the connection/session/replication flow using
the linked Epic sources. Unsupported platform validation remains explicitly
pending rather than being inferred from portable macOS evidence.
