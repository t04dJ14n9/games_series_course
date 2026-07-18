# Replicating UObjects in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

> Source: https://dev.epicgames.com/documentation/en-us/unreal-engine/replicating-uobjects-in-unreal-engine
> Collected: 2026-07-17
> Published: Unknown
> Unreal Engine: 5.8
> Category: Network Multiplayer Programming
> Scope: taxonomy
> Consumed by: [Ue58 Authority Replication Rpcs](../../../wiki/unreal-engine/ue58-authority-replication-rpcs.md)

## Version Evidence

title: Replicating UObjects in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

## Source Outline

1. Object Replication
2. Replicating Objects as Actor Subobjects
3. Default Versus Dynamic
4. Default Subobject Replication
5. Dynamic Subobject Replication
6. Required Setup
7. Registered Subobjects List
8. Steps to Use Registered Subobjects List
9. Modifying or Deleting a Subobject
10. Push Model
11. Additional Steps for Iris
12. Replicate Subobjects Function
13. Steps to Use Replicate Subobjects
14. Complex Replication Conditions
15. Create and Use a Replication Group
16. Object Remote Procedure Calls
17. Actor Component Subobjects
18. Server and Client Subobject Lists
19. Debugging
20. Resources
21. Classes
22. MyActor
23. MyObject

## Technical Record

### Dynamic Subobject Replication
- Dynamic subobjects are created by server gameplay and become usable on a client only after the replicated reference has been created and mapped there.

### Registered Subobjects List
- The registered-list approach replaces per-subobject virtual calls with an explicitly maintained collection.

### Modifying or Deleting a Subobject
- Remove a registered subobject before destruction; otherwise the list retains a raw pointer that can crash after garbage collection.

### Additional Steps for Iris
- Iris requires the registered list and replication-fragment registration for replicated UObject types that are neither actors nor actor components.

### Server and Client Subobject Lists
- Replay-capable clients should also maintain subobject lists because recording can temporarily give client actors local authority.

## Commands and Configuration

### Disable registered-list default
```ini
net.SubObjects.DefaultUseSubObjectReplicationList=0
```

## Constraints and Feature Status

- Deprecated
- The virtual ReplicateSubobjects route is Deprecated; Iris uses the registered subobjects list instead.

## Related Official Sources

No related official source was retained.
