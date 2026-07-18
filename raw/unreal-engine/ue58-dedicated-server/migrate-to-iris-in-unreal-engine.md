# Migrate to Iris in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

> Source: https://dev.epicgames.com/documentation/en-us/unreal-engine/migrate-to-iris-in-unreal-engine
> Collected: 2026-07-17
> Published: Unknown
> Unreal Engine: 5.8
> Category: Iris Replication System
> Scope: taxonomy
> Consumed by: [Ue58 Iris And Replication Graph](../../../wiki/unreal-engine/ue58-iris-and-replication-graph.md)

## Version Evidence

title: Migrate to Iris in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

## Source Outline

1. Migrate to Iris
2. Prerequisite topics
3. Push Model
4. Replicated Properties
5. Remote Procedure Calls
6. Subobject Replication
7. Custom Network Serializers
8. Fast Array Replication
9. Peer-to-Peer
10. Differences Specific to Replication Graph

## Technical Record

### Push Model
- Iris prefers push-based dirty-state notification, but it can poll an object at NetUpdateFrequency when push model is not active for that object.

### Subobject Replication
- Migration requires registered subobject lists; non-actor and non-component UObjects also register Iris replication fragments.

### Custom Network Serializers
- A custom NetSerialize struct needs an Iris serializer or an explicit vetted reflection-serialization declaration to avoid descriptor warnings.

### Differences Specific to Replication Graph
- A network driver selects Iris or Replication Graph, never both; Iris filters and prioritizers replace graph-node selection behavior.

## Commands and Configuration

### Enable registered subobjects
```cpp
bReplicateUsingRegisteredSubObjectList = true;
```

### Vetted struct serializer configuration
```ini
[/Script/IrisCore.ReplicationStateDescriptorConfig]
	; Declarate structs that are vetted to work using reflection based struct serialization even though there exists a custom NetSerialize function for the struct
	+SupportsStructNetSerializerList=(StructName=STRUCT_NAME)
```

## Constraints and Feature Status

- Experimental
- Use caution when shipping
- Iris is Experimental and should be used with shipping caution; generic-replication compatibility is retained where possible, but migration changes can still be required.

## Related Official Sources

No related official source was retained.
