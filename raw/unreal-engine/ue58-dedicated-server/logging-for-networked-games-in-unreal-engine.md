# Logging for Networked Games in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

> Source: https://dev.epicgames.com/documentation/en-us/unreal-engine/logging-for-networked-games-in-unreal-engine
> Collected: 2026-07-17
> Published: Unknown
> Unreal Engine: 5.8
> Category: Debugging and Optimization
> Scope: taxonomy
> Consumed by: [Ue58 Network Testing Debugging Profiling](../../../wiki/unreal-engine/ue58-network-testing-debugging-profiling.md)

## Version Evidence

title: Logging for Networked Games in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

## Source Outline

1. Logging
2. Logging for Networked Games
3. Command-Line Argument
4. Console Command
5. Engine Configuration
6. Helpful Errors

## Technical Record

### Logging for Networked Games
- Client and server logs should use the narrowest relevant categories, with verbosity raised only enough to expose the failing subsystem.

### Command-Line Argument
- LogCmds sets category verbosity at process launch, which is useful when the failure happens before interactive console access.

### Console Command
- The Log command adjusts a category during a running session for focused investigation.

### Engine Configuration
- Core.Log entries persist category verbosity choices in project configuration.

## Commands and Configuration

### Launch with verbose network traffic
```text
-LogCmds="LogNetTraffic VeryVerbose"
```

### Change runtime network logging
```text
Log LogNetTraffic Verbose
```

### Persist network log categories
```ini
[Core.Log]
LogNetPackageMap=Log
LogNetTraffic=Verbose
LogRep=VeryVerbose
```

## Constraints and Feature Status

No platform, feature-status, or compatibility constraint is present on this source page.

## Related Official Sources

No related official source was retained.
