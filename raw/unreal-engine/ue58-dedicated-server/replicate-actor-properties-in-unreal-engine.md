# Replicate Actor Properties in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

> Source: https://dev.epicgames.com/documentation/en-us/unreal-engine/replicate-actor-properties-in-unreal-engine
> Collected: 2026-07-17
> Published: Unknown
> Unreal Engine: 5.8
> Category: Network Multiplayer Programming
> Scope: taxonomy
> Consumed by: [Ue58 Authority Replication Rpcs](../../../wiki/unreal-engine/ue58-authority-replication-rpcs.md)

## Version Evidence

title: Replicate Actor Properties in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

## Source Outline

1. Replicate Actor Properties
2. Replicate Actor Properties
3. Add a Replicated Property
4. Add a Replicated Using Property
5. Usage of Parameters in RepNotify
6. Differences with RepNotify in C++ and Blueprint
7. Add a Not Replicated Property
8. Conditional Replication
9. Add a Replication Condition
10. Add a RepNotify Condition
11. Replication Condition Reference
12. Custom Property Replication
13. Add a Custom Replication Condition
14. Custom Property Replication Macros
15. Replicate Object References
16. Add a Replicated Object Reference
17. Guidelines For Network Object References
18. Stably Named Objects
19. Property Replication Reference

## Technical Record

### Add a Replicated Property
- A replicated property needs a replication UPROPERTY marker and lifetime registration through GetLifetimeReplicatedProps.

### Add a Replicated Using Property
- ReplicatedUsing associates incoming property updates with an OnRep callback, allowing client-side response to synchronized state.

### Conditional Replication
- Lifetime registration is permanent for the object; secondary conditions narrow delivery beyond the normal changed-value test.

### Custom Property Replication
- Custom active overrides are per actor rather than per connection, so their decision must not depend on connection-specific state.

### Replicate Object References
- The authoritative server assigns network identifiers for replicated object references and distributes that mapping to clients.

## Commands and Configuration

No command or configuration block is present on this source page.

## Constraints and Feature Status

No platform, feature-status, or compatibility constraint is present on this source page.

## Related Official Sources

No related official source was retained.
