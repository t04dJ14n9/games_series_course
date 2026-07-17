# Overview of Online Services in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

> Source: https://dev.epicgames.com/documentation/en-us/unreal-engine/overview-of-online-services-in-unreal-engine
> Collected: 2026-07-17
> Published: Unknown
> Unreal Engine: 5.8
> Category: Companion: Online Services
> Scope: explicit_companion
> Consumed by: [Ue58 Sessions Eos Common User Lyra](../../../wiki/unreal-engine/ue58-sessions-eos-common-user-lyra.md)

## Version Evidence

title: Overview of Online Services in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

## Source Outline

1. Online Services Overview
2. Design Philosophy
3. Event Callback and Listening
4. Callback Format
5. Interfaces
6. Functions
7. Parameters
8. Return Types
9. TOnlineResult
10. TOnlineAsyncOpHandle
11. TOnlineEvent
12. Using Online Services or Online Subsystem
13. Online Services
14. Online Subsystem
15. Configuration
16. Use an Interface
17. Run an Interface with a Console Command

## Technical Record

### Design Philosophy
- Service-specific interfaces expose a common API, while remote operations use handles because network and backend completion times are unpredictable.

### TOnlineAsyncOpHandle
- An asynchronous handle invokes OnComplete for success, error, timeout, or other terminal state and supplies a result-or-error value.

### TOnlineEvent
- Event listeners may register multiple callbacks; retaining the returned delegate handle keeps the binding alive until explicit unbind or destruction.

### Using Online Services or Online Subsystem
- Online Services targets future-facing or custom-backend work, while Online Subsystem remains the documented choice for a near-term release.

### Configuration
- The OnlineServices module loads the configured default provider and routes interface acquisition through that service selection.

## Commands and Configuration

### Select the default online service
```ini
[OnlineServices]
DefaultServices=<DEFAULT_PLATFORM_IDENTIFIER>
```

## Constraints and Feature Status

- Beta
- Use caution when shipping
- Online Services is Beta and has not been validated in shipping titles; use caution when shipping and prefer Online Subsystem for a near-term release.
- When targeting PlayStation or Xbox, configure the corresponding provider for that platform.

## Related Official Sources

No related official source was retained.
