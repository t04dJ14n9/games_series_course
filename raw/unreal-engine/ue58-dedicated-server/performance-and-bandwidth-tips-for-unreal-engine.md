# Performance and Bandwidth Tips for Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

> Source: https://dev.epicgames.com/documentation/en-us/unreal-engine/performance-and-bandwidth-tips-for-unreal-engine
> Collected: 2026-07-17
> Published: Unknown
> Unreal Engine: 5.8
> Category: Debugging and Optimization
> Scope: taxonomy
> Consumed by: [Ue58 Network Testing Debugging Profiling](../../../wiki/unreal-engine/ue58-network-testing-debugging-profiling.md)

## Version Evidence

title: Performance and Bandwidth Tips for Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

## Source Outline

1. Performance and Bandwidth Tips

## Technical Record

### Performance and Bandwidth Tips
- Optimize actor replication in order: avoid replication where possible, reduce update rate, use dormancy, apply relevancy, then lower NetClientTicksPerSecond.
- Replicate only state that cannot be derived locally, and use quantized network types when their precision is adequate.
- FName RPC parameters generally transmit their string content on each call, which can create substantial overhead.

## Commands and Configuration

No command or configuration block is present on this source page.

## Constraints and Feature Status

No platform, feature-status, or compatibility constraint is present on this source page.

## Related Official Sources

No related official source was retained.
