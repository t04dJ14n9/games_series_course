# Using the Network Profiler in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

> Source: https://dev.epicgames.com/documentation/en-us/unreal-engine/using-the-network-profiler-in-unreal-engine
> Collected: 2026-07-17
> Published: Unknown
> Unreal Engine: 5.8
> Category: Debugging and Optimization
> Scope: taxonomy
> Consumed by: [Ue58 Network Testing Debugging Profiling](../../../wiki/unreal-engine/ue58-network-testing-debugging-profiling.md)

## Version Evidence

title: Using the Network Profiler in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

## Source Outline

1. Network Profiler
2. Record a Profiling Session
3. With a Command-Line Argument
4. With a Console Command
5. File Save Location
6. Server and client considerations
7. View a Profiling Session
8. User Interface
9. View Tabs
10. Chart, Filters, Details
11. All Actors
12. All Properties
13. All RPCs
14. All Objects
15. Chart
16. Stats List
17. Details
18. Summary
19. Actors
20. Token Details
21. Apply Filters

## Technical Record

### Record a Profiling Session
- Capture requires a build with stat tracking enabled, typically a debug or editor build with STATS active.

### Server and client considerations
- Server captures contain actor and property replication detail; a client capture mainly details RPC traffic sent by that client.

### All Actors
- Aggregate tabs compare total size, average size, and send counts for actors, properties, RPCs, and objects across the capture.

### Token Details
- Frame token detail attributes bytes to replicated actors, properties, RPCs, bunches, and final socket sends.

## Commands and Configuration

### Capture from process start
```text
networkprofiler=true
```

### Start runtime capture
```text
netprofile enable
```

### Stop runtime capture
```text
netprofile disable
```

## Constraints and Feature Status

No platform, feature-status, or compatibility constraint is present on this source page.

## Related Official Sources

No related official source was retained.
