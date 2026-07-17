# Components of Iris in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

> Source: https://dev.epicgames.com/documentation/en-us/unreal-engine/components-of-iris-in-unreal-engine
> Collected: 2026-07-17
> Published: Unknown
> Unreal Engine: 5.8
> Category: Iris Replication System
> Scope: taxonomy
> Consumed by: [Ue58 Iris And Replication Graph](../../../wiki/unreal-engine/ue58-iris-and-replication-graph.md)

## Version Evidence

title: Components of Iris in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

## Source Outline

1. Components of Iris
2. Interface
3. Replication Bridge
4. Control Replication
5. Begin Replication
6. Access Replication Bridge
7. End Replication
8. State Tracking
9. Replication System
10. Access Replication System
11. Process Flow of Replication System
12. Sending Machine
13. Pre-Send Update
14. Send Update
15. Receiving Machine
16. More Information

## Technical Record

### Replication Bridge
- The bridge owns the boundary between gameplay instances and Iris, including net-object lifetime, protocols, and handle lookup.

### Begin Replication
- Beginning replication builds a type-level protocol shared by instances and an instance protocol that locates outgoing and incoming state for one object.

### State Tracking
- Replication states track dirty members and notify Iris that an object has pending data, avoiding continuous gameplay-object polling.

### Replication System
- After obtaining a handle from the bridge, gameplay can use the replication-system API to set connection filters and priorities.

### Pre-Send Update
- The pre-send phase performs shared work and is the only sending stage that reads gameplay data directly.

## Commands and Configuration

No command or configuration block is present on this source page.

## Constraints and Feature Status

- Experimental
- Use caution when shipping
- These Iris APIs are Experimental; use caution when shipping them.

## Related Official Sources

No related official source was retained.
