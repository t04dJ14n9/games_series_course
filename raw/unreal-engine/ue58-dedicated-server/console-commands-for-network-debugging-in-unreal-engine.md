# Console Commands For Network Debugging in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

> Source: https://dev.epicgames.com/documentation/en-us/unreal-engine/console-commands-for-network-debugging-in-unreal-engine
> Collected: 2026-07-17
> Published: Unknown
> Unreal Engine: 5.8
> Category: Debugging and Optimization
> Scope: taxonomy
> Consumed by: [Ue58 Network Testing Debugging Profiling](../../../wiki/unreal-engine/ue58-network-testing-debugging-profiling.md)

## Version Evidence

title: Console Commands For Network Debugging in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

## Source Outline

1. Console Commands
2. Console Commands for Network Debugging
3. Networking
4. Console Variables
5. Console Commands
6. Iris
7. Console Variables
8. Console Commands
9. Check Console Variable State

## Technical Record

### Console Variables
- Networking controls use net. and p.net. prefixes and can change replication, packet simulation, diagnostics, and networked-physics behavior at runtime.

### Console Commands
- The command catalog includes targeted connection, channel, replication, bandwidth, and simulated-client diagnostics; state-changing commands belong in controlled test sessions.

### Iris
- Iris-specific controls use the net.iris. prefix and expose polling, filtering, prioritization, serialization, RPC, and validation behavior.

### Check Console Variable State
- A question mark queries one variable, while DumpCVars and DumpCCmds enumerate variables and commands for inspection.

## Commands and Configuration

### Disconnect all simulated clients
```text
net.DisconnectSimulatedConnections 0
```

### List console variables
```text
DumpCVars
```

### List console commands
```text
DumpCCmds
```

## Constraints and Feature Status

- Deprecated
- The source marks some catalog entries Deprecated; check current replacements before adopting a legacy control.
- Push-model dirtiness in backward compatibility mode requires its documented enablement prerequisites.

## Related Official Sources

No related official source was retained.
