# Using Steam Sockets in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

> Source: https://dev.epicgames.com/documentation/en-us/unreal-engine/using-steam-sockets-in-unreal-engine
> Collected: 2026-07-17
> Published: Unknown
> Unreal Engine: 5.8
> Category: Deploying Multiplayer Games
> Scope: taxonomy
> Consumed by: [Ue58 Build Cook Package Run](../../../wiki/unreal-engine/ue58-build-cook-package-run.md), [Ue58 Deployment Operations Replays Security](../../../wiki/unreal-engine/ue58-deployment-operations-replays-security.md)

## Version Evidence

title: Using Steam Sockets in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

## Source Outline

1. Using Steam Sockets
2. Prerequisite topics
3. Enabling the Steam Sockets Plugin
4. Using Steam Sockets Features

## Technical Record

### Enabling the Steam Sockets Plugin
- The workflow enables the plugin, restarts the editor, and assigns the Steam Sockets network driver in the project's engine configuration.

### Using Steam Sockets Features
- Steam networking is the default socket subsystem when enabled; migration settings can switch to the older protocol or control peer-to-peer relay behavior.

## Commands and Configuration

### Steam Sockets network driver
```ini
[/Script/Engine.GameEngine] !NetDriverDefinitions=ClearArray +NetDriverDefinitions=(DefName="GameNetDriver",DriverClassName="/Script/SteamSockets.SteamSocketsNetDriver",DriverClassNameFallback="/Script/SteamSockets.SteamNetSocketsNetDriver")
```

## Constraints and Feature Status

- The bUseSteamNetworking switch remains available for backward compatibility with projects migrating from the earlier Steam networking protocol.

## Related Official Sources

No related official source was retained.
