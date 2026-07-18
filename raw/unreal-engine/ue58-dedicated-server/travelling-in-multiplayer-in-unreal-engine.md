# Travelling in Multiplayer in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

> Source: https://dev.epicgames.com/documentation/en-us/unreal-engine/travelling-in-multiplayer-in-unreal-engine
> Collected: 2026-07-17
> Published: Unknown
> Unreal Engine: 5.8
> Category: Managing Sessions
> Scope: taxonomy
> Consumed by: [Ue58 Sessions Eos Common User Lyra](../../../wiki/unreal-engine/ue58-sessions-eos-common-user-lyra.md)

## Version Evidence

title: Travelling in Multiplayer in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

## Source Outline

1. Travelling in Multiplayer
2. Seamless and non-seamless travel
3. UEngine::Browse
4. UWorld::ServerTravel
5. APlayerController::ClientTravel
6. Enabling Seamless Travel
7. Seamless Travel Flow
8. Persisting Actors across Seamless Travel

## Technical Record

### Seamless and non-seamless travel
- Seamless travel avoids blocking the server; non-seamless client travel disconnects and reconnects around the map change.

### UWorld::ServerTravel
- ServerTravel moves the authoritative world and directs connected clients to follow it.

### APlayerController::ClientTravel
- A client-side call joins another server, while a server-side call directs only that controller to a destination.

### Enabling Seamless Travel
- Seamless travel uses a transition map and requires the game mode's seamless-travel setting.

## Commands and Configuration

No command or configuration block is present on this source page.

## Constraints and Feature Status

No platform, feature-status, or compatibility constraint is present on this source page.

## Related Official Sources

No related official source was retained.
