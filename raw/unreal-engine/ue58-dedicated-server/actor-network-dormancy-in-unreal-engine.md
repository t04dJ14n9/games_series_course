# Actor Network Dormancy in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

> Source: https://dev.epicgames.com/documentation/en-us/unreal-engine/actor-network-dormancy-in-unreal-engine
> Collected: 2026-07-17
> Published: Unknown
> Unreal Engine: 5.8
> Category: Network Multiplayer Programming
> Scope: taxonomy
> Consumed by: [Ue58 Authority Replication Rpcs](../../../wiki/unreal-engine/ue58-authority-replication-rpcs.md)

## Version Evidence

title: Actor Network Dormancy in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

## Source Outline

1. Actor Network Dormancy
2. How to Use Network Dormancy
3. Change an Actor's Network Dormancy
4. Network Dormancy States
5. Wake a Dormant Actor
6. Set Net Dormancy
7. Flush Net Dormancy
8. Force Net Update
9. When to Use Wake Methods
10. Dormancy with Blueprint Actors
11. Dormancy and Replication Graph
12. Debugging Network Dormancy
13. Logging
14. Console Variables

## Technical Record

### Actor Network Dormancy
- Dormancy reduces server work by excluding inactive replicated actors from per-connection change consideration.

### Flush Net Dormancy
- FlushNetDormancy schedules at least one relevant update without normally changing dormancy, except that an initially dormant actor becomes fully dormant.

### Force Net Update
- ForceNetUpdate also flushes dormancy and guarantees consideration on the next network update, making it suitable for a one-frame change.

### When to Use Wake Methods
- Wake or flush an actor before changing replicated state; changing it while dormant can leave the new value undetected.

## Commands and Configuration

### Constructor dormancy setting
```cpp
NetDormancy = ENetDormancy::DORM_DormantAll;
```

## Constraints and Feature Status

No platform, feature-status, or compatibility constraint is present on this source page.

## Related Official Sources

No related official source was retained.
