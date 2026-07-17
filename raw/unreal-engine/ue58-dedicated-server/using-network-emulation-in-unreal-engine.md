# Using Network Emulation in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

> Source: https://dev.epicgames.com/documentation/en-us/unreal-engine/using-network-emulation-in-unreal-engine
> Collected: 2026-07-17
> Published: Unknown
> Unreal Engine: 5.8
> Category: Debugging and Optimization
> Scope: taxonomy
> Consumed by: [Ue58 Network Testing Debugging Profiling](../../../wiki/unreal-engine/ue58-network-testing-debugging-profiling.md)

## Version Evidence

title: Using Network Emulation in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

## Source Outline

1. Network Emulation
2. Enable Network Emulation
3. Unreal Editor
4. Command-Line
5. Console
6. Configuration Files
7. Settings Reference
8. Recommendations for Use

## Technical Record

### Network Emulation
- Packet simulation adds lag and loss to otherwise ideal local or LAN tests so poor-connectivity defects can be reproduced before deployment.

### Unreal Editor
- Editor multiplayer settings provide Custom, Average, and Bad profiles with distinct incoming and outgoing packet controls.

### Configuration Files
- PacketSimulationSettings makes an emulation profile repeatable through engine configuration rather than an interactive-only setup.

### Recommendations for Use
- Local and LAN validation should include severe conditions because perfect links conceal timing bugs, exploits, and performance weaknesses.

## Commands and Configuration

### Set a launch-time emulation value
```text
<SETTING_NAME>=<VALUE>
```

### Set a runtime emulation value
```text
NetEmulation.<SETTING_NAME> <VALUE>
```

### Persist packet simulation settings
```ini
[PacketSimulationSettings]
<SETTING_NAME>=<VALUE>
<SETTING_NAME>=<VALUE>
...
```

## Constraints and Feature Status

No platform, feature-status, or compatibility constraint is present on this source page.

## Related Official Sources

No related official source was retained.
