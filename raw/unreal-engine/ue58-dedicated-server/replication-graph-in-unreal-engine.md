# Replication Graph in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

> Source: https://dev.epicgames.com/documentation/en-us/unreal-engine/replication-graph-in-unreal-engine
> Collected: 2026-07-17
> Published: Unknown
> Unreal Engine: 5.8
> Category: Replication Graph
> Scope: taxonomy
> Consumed by: [Ue58 Iris And Replication Graph](../../../wiki/unreal-engine/ue58-iris-and-replication-graph.md)

## Version Evidence

title: Replication Graph in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

## Source Outline

1. Replication Graph
2. Structure
3. Enabling The System
4. Configuration (.ini) Files
5. Binding In Code
6. High-Level Example

## Technical Record

### Replication Graph
- Replication Graph targets servers with many clients and actors by avoiding a conventional actor-by-connection relevance evaluation.

### Structure
- Persistent nodes build and reuse per-connection actor lists across frames; custom nodes can exploit game-specific roles and spatial behavior.

### Enabling The System
- A project selects a custom replication driver through engine configuration or a delegate chosen at runtime; the documented example excludes console split-screen builds.

### High-Level Example
- Separating always-relevant, owner-specific, dormancy-aware, and spatial actors into suitable nodes reduces server CPU used to prepare outgoing lists.

## Commands and Configuration

### Replication driver configuration
```ini
[/Script/OnlineSubsystemUtils.IpNetDriver]
ReplicationDriverClassName="/Script/ProjectName.ClassName"
```

## Constraints and Feature Status

No platform, feature-status, or compatibility constraint is present on this source page.

## Related Official Sources

No related official source was retained.
