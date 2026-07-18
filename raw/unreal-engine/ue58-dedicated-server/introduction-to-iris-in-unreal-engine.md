# Introduction to Iris in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

> Source: https://dev.epicgames.com/documentation/en-us/unreal-engine/introduction-to-iris-in-unreal-engine
> Collected: 2026-07-17
> Published: Unknown
> Unreal Engine: 5.8
> Category: Iris Replication System
> Scope: taxonomy
> Consumed by: [Ue58 Iris And Replication Graph](../../../wiki/unreal-engine/ue58-iris-and-replication-graph.md)

## Version Evidence

title: Introduction to Iris in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

## Source Outline

1. Introduction to Iris
2. Overview
3. Use Iris in Your Project
4. Enable or Disable Iris at Runtime
5. Disable Compiling Unreal Engine with Iris
6. Performance Improvements
7. Design
8. Primary Components of Iris
9. Replication System
10. Replication System Components
11. Replication Bridge
12. Important Concepts
13. Net Object
14. Replication State
15. Replication State Descriptor
16. Replication Protocol
17. Replication Fragment
18. Replication Instance Protocol
19. Net Handle
20. Flow of Iris Operation
21. Registration
22. Game Code
23. Iris
24. Sender
25. Pre-Send Update
26. Send Update
27. Net Token Data Stream
28. Replication Data Stream
29. Receiver
30. Net Token Data Stream
31. Replication Data Stream

## Technical Record

### Overview
- Iris relies on gameplay notifying replication about changes, enabling shared work and reducing repeated per-connection processing.

### Use Iris in Your Project
- The engine includes Iris support, but a project must enable the plugin, target support, registered subobjects, and the appropriate system settings.

### Design
- Iris keeps a quantized copy of replicated state so expensive conversion work can be reused across connections and parallelized.

### Net Handle
- BeginReplication returns the identifier that links an Iris net object to its gameplay object for later API operations.

### Flow of Iris Operation
- The operating path runs from gameplay registration through pre-send state collection and packet streams to receiver-side state application.

## Commands and Configuration

### Iris system settings
```ini
[SystemSettings]
         ; Required for Iris:
         net.SubObjects.DefaultUseSubObjectReplicationList=1
         ; Required if net.Iris.PushModelMode is set to 1:
         ; net.IsPushModelEnabled=1
         ; Required if using an engine version past 5.1 where Iris compilation is enabled by default:
         net.Iris.UseIrisReplication=1
```

### Enable Iris at runtime
```text
-UseIrisReplication=1
```

### Disable Iris at runtime
```text
-UseIrisReplication=0
```

## Constraints and Feature Status

- Experimental
- Use caution when shipping
- Iris is Experimental and opt-in; use caution when shipping it.

## Related Official Sources

No related official source was retained.
