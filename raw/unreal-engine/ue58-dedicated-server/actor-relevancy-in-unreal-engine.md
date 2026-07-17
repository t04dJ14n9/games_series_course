# Actor Relevancy in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

> Source: https://dev.epicgames.com/documentation/en-us/unreal-engine/actor-relevancy-in-unreal-engine
> Collected: 2026-07-17
> Published: Unknown
> Unreal Engine: 5.8
> Category: Companion: Actor Relevancy
> Scope: explicit_companion
> Consumed by: [Ue58 Authority Replication Rpcs](../../../wiki/unreal-engine/ue58-authority-replication-rpcs.md)

## Version Evidence

title: Actor Relevancy in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

## Source Outline

1. Actor Relevancy
2. Obtain an Actor’s Relevancy
3. Make an Actor Relevant
4. Override Actor Relevancy
5. How Relevancy is Determined
6. Parameters
7. Relevancy Logic
8. Customize Relevancy Settings
9. Relevancy Reference
10. Functions
11. Properties

## Technical Record

### Actor Relevancy
- Relevancy is evaluated per connection, so two clients can legitimately receive different replicated views of the same authoritative world.

### How Relevancy is Determined
- The generic actor path considers ownership, always-relevant and owner-only settings, attachment or ownership relationships, hidden state, and distance policy.

### Customize Relevancy Settings
- Project overrides must preserve correctness while reducing per-connection replication work and bandwidth.

## Commands and Configuration

No command or configuration block is present on this source page.

## Constraints and Feature Status

No platform, feature-status, or compatibility constraint is present on this source page.

## Related Official Sources

No related official source was retained.
