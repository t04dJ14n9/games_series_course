# Replicating Actor Components in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

> Source: https://dev.epicgames.com/documentation/en-us/unreal-engine/replicating-actor-components-in-unreal-engine
> Collected: 2026-07-17
> Published: Unknown
> Unreal Engine: 5.8
> Category: Network Multiplayer Programming
> Scope: taxonomy
> Consumed by: [Ue58 Authority Replication Rpcs](../../../wiki/unreal-engine/ue58-authority-replication-rpcs.md)

## Version Evidence

title: Replicating Actor Components in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

## Source Outline

1. Actor Component Replication
2. Types of Actor Components
3. Static Actor Components
4. Replicate a Static Actor Component
5. Dynamic Actor Components
6. Replicate a Dynamic Actor Component
7. Blueprint Actor Components
8. Replicate a Static Blueprint Actor Component
9. Replicate a Dynamic Blueprint Actor Component
10. Replicate Actor Component Properties
11. Actor Component Remote Procedure Calls
12. Replicate Actor Component Subobjects
13. Bandwidth Overhead

## Technical Record

### Actor Component Replication
- Components are not networked automatically; a replicated owning actor can carry a component's properties, subobjects, and RPCs once the component is enabled for replication.

### Dynamic Actor Components
- Server-created dynamic replicated components propagate their creation and removal, whereas a client-created component remains local.

### Replicate Actor Component Subobjects
- Subobject conditions are evaluated only after the owning component reaches that connection, so a component-level exclusion can prevent its subobjects from ever arriving.

### Bandwidth Overhead
- Every replicated component adds identifier, class, and deletion bookkeeping, so component granularity has a measurable bandwidth cost.

## Commands and Configuration

No command or configuration block is present on this source page.

## Constraints and Feature Status

No platform, feature-status, or compatibility constraint is present on this source page.

## Related Official Sources

No related official source was retained.
