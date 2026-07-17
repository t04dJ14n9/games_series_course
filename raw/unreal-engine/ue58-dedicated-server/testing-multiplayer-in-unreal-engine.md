# Testing Multiplayer in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

> Source: https://dev.epicgames.com/documentation/en-us/unreal-engine/testing-multiplayer-in-unreal-engine
> Collected: 2026-07-17
> Published: Unknown
> Unreal Engine: 5.8
> Category: Debugging and Optimization
> Scope: taxonomy
> Consumed by: [Ue58 Network Testing Debugging Profiling](../../../wiki/unreal-engine/ue58-network-testing-debugging-profiling.md)

## Version Evidence

title: Testing Multiplayer in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

## Source Outline

1. Testing Multiplayer
2. Multiplayer Play Options
3. Set Number of Players
4. Adjusting Play Windows
5. Advanced Settings
6. Multiplayer Options
7. Listen Server vs. Dedicated Server
8. Run a Dedicated Server

## Technical Record

### Set Number of Players
- Editor play settings choose the number of simulated participants and create a client window for each added player.

### Multiplayer Options
- Single-process mode hosts several play windows in one editor process; disabling it exposes options for separate instances, server launch, and ports.

### Listen Server vs. Dedicated Server
- A listen host is both authority and local player, while a dedicated host has no local participant, visuals, or input processing.

### Run a Dedicated Server
- The editor can add a dedicated server instance to the play session through the Run Dedicated Server option.

## Commands and Configuration

No command or configuration block is present on this source page.

## Constraints and Feature Status

- When separate PIE windows are selected, layout behavior and available multiplayer options change; this is conditional on the window-mode setting.

## Related Official Sources

No related official source was retained.
