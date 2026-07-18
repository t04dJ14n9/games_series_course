# Networking Insights in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

> Source: https://dev.epicgames.com/documentation/en-us/unreal-engine/networking-insights-in-unreal-engine
> Collected: 2026-07-17
> Published: Unknown
> Unreal Engine: 5.8
> Category: Companion: Networking Insights
> Scope: explicit_companion
> Consumed by: [Ue58 Network Testing Debugging Profiling](../../../wiki/unreal-engine/ue58-network-testing-debugging-profiling.md)

## Version Evidence

title: Networking Insights in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

## Source Outline

1. Networking Insights
2. Setup
3. Using Networking Insights
4. Networking Insights Window
5. Packet Overview Panel
6. Packet Content Panel
7. Filtering
8. Connection Selection Panel
9. Net Stats Panel
10. Net Stats Counters
11. Net Stats Counter Macros
12. Example Data
13. Replicated Objects
14. RPCs
15. Split Bunches
16. Sub-Objects

## Technical Record

### Setup
- A Networking Insights investigation begins with an Unreal Insights trace that includes the network events needed for later packet analysis.

### Packet Overview Panel
- The packet timeline exposes packet size and delivery context so a spike can be correlated with the active connection and frame interval.

### Packet Content Panel
- Packet contents attribute traffic to replicated objects, properties, RPCs, bunches, and subobjects rather than stopping at aggregate bytes.

### Net Stats Panel
- Net Stats counters and filtering support evidence-driven comparison of traffic categories across a selected trace interval.

## Commands and Configuration

No command or configuration block is present on this source page.

## Constraints and Feature Status

No platform, feature-status, or compatibility constraint is present on this source page.

## Related Official Sources

No related official source was retained.
