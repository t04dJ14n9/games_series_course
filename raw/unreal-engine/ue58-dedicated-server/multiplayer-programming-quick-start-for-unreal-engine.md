# Multiplayer Programming Quick Start for Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

> Source: https://dev.epicgames.com/documentation/en-us/unreal-engine/multiplayer-programming-quick-start-for-unreal-engine
> Collected: 2026-07-17
> Published: Unknown
> Unreal Engine: 5.8
> Category: Basics
> Scope: taxonomy
> Consumed by: [Ue58 Dedicated Server Handbook](../../../wiki/unreal-engine/ue58-dedicated-server-handbook.md), [Ue58 Authority Replication Rpcs](../../../wiki/unreal-engine/ue58-authority-replication-rpcs.md)

## Version Evidence

title: Multiplayer Programming Quick Start for Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

## Source Outline

1. Multiplayer Programming Quick Start
2. 1. Essential Setup
3. 2. Replicating the Player's Health with RepNotifies
4. 3. Making the Player Respond to Damage
5. 4. Creating a Projectile with Replication
6. 5. Making the Projectile Cause Damage
7. 6. Shooting the Projectile
8. 7. Test Your Game
9. Final Result
10. On Your Own
11. Code Samples

## Technical Record

### 2. Replicating the Player's Health with RepNotifies
- The example registers health for replication and uses a RepNotify callback so clients react when the server-provided value arrives, without a separate notification RPC.

### 3. Making the Player Respond to Damage
- Damage handling and health mutation are restricted to authority, keeping the server responsible for the outcome.

### 6. Shooting the Projectile
- A client requests firing through a reliable server RPC; the server performs the replicated projectile spawn.

### 7. Test Your Game
- The walkthrough validates the result in-editor with listen-server mode and two players.

## Commands and Configuration

No command or configuration block is present on this source page.

## Constraints and Feature Status

No platform, feature-status, or compatibility constraint is present on this source page.

## Related Official Sources

No related official source was retained.
