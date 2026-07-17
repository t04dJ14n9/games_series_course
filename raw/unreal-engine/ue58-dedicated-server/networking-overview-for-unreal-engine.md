# Networking Overview for Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

> Source: https://dev.epicgames.com/documentation/en-us/unreal-engine/networking-overview-for-unreal-engine
> Collected: 2026-07-17
> Published: Unknown
> Unreal Engine: 5.8
> Category: Basics
> Scope: taxonomy
> Consumed by: [Ue58 Dedicated Server Handbook](../../../wiki/unreal-engine/ue58-dedicated-server-handbook.md), [Ue58 Authority Replication Rpcs](../../../wiki/unreal-engine/ue58-authority-replication-rpcs.md)

## Version Evidence

title: Networking Overview for Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

## Source Outline

1. Networking Overview
2. Plan Early for Multiplayer
3. Unreal Engine Networking Architecture
4. Client-Server Gameplay Example
5. Fundamental Networking Concepts
6. Network Modes
7. Server Types
8. Listen Server
9. Dedicated Server
10. Replication
11. Actor Replication
12. Debugging, Profiling, and Testing
13. Replication Systems
14. Generic Replication System
15. Key Features
16. Replication Graph
17. Iris Replication System
18. Key Features
19. Networking Tips
20. Tutorials

## Technical Record

### Unreal Engine Networking Architecture
- Networked play uses a client-server model: the server owns the authoritative game state, while clients present local views and submit player input.

### Dedicated Server
- A dedicated server has no local player or rendering workload, which improves fairness and leaves more capacity for gameplay and network processing.

### Replication Systems
- Generic replication remains the default, Replication Graph is intended for large actor populations, and Iris adds newer replication mechanisms alongside familiar actor and RPC behavior.

## Commands and Configuration

No command or configuration block is present on this source page.

## Constraints and Feature Status

No platform, feature-status, or compatibility constraint is present on this source page.

## Related Official Sources

No related official source was retained.
