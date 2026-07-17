# Testing and Debugging Networked Games in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

> Source: https://dev.epicgames.com/documentation/en-us/unreal-engine/testing-and-debugging-networked-games-in-unreal-engine
> Collected: 2026-07-17
> Published: Unknown
> Unreal Engine: 5.8
> Category: Debugging and Optimization
> Scope: taxonomy
> Consumed by: [Ue58 Network Testing Debugging Profiling](../../../wiki/unreal-engine/ue58-network-testing-debugging-profiling.md)

## Version Evidence

title: Testing and Debugging Networked Games in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

## Source Outline

1. Debugging Guide
2. Testing Networking Options In Unreal Editor
3. Multiplayer Options
4. Launching a Dedicated Server
5. Connecting to Standalone Server instances
6. Debugging Multiple Client and Server Instances
7. Profiling Networked Games
8. Networking Insights
9. Network Profiler
10. Gauntlet Automation Framework
11. Functional Testing

## Technical Record

### Launching a Dedicated Server
- Editor multiplayer options can launch a server as a separate process; standalone clients are not automatically attached to that process.

### Connecting to Standalone Server instances
- A standalone client may connect directly with the open command and the server address, or exercise the project's discover-and-join session flow.

### Debugging Multiple Client and Server Instances
- Per-instance context, connection pointers, and local roles help distinguish which server or client a debugger is currently observing.

### Functional Testing
- Functional tests can run in multiplayer modes, but a single test cannot coordinate assertions across both server and client instances.

## Commands and Configuration

### Connect a standalone client
```text
open 127.0.0.1:<PORT>
```

## Constraints and Feature Status

No platform, feature-status, or compatibility constraint is present on this source page.

## Related Official Sources

No related official source was retained.
