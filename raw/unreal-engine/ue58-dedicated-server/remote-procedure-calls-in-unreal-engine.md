# Remote Procedure Calls in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

> Source: https://dev.epicgames.com/documentation/en-us/unreal-engine/remote-procedure-calls-in-unreal-engine
> Collected: 2026-07-17
> Published: Unknown
> Unreal Engine: 5.8
> Category: Companion: Remote Procedure Calls
> Scope: explicit_companion
> Consumed by: [Ue58 Authority Replication Rpcs](../../../wiki/unreal-engine/ue58-authority-replication-rpcs.md)

## Version Evidence

title: Remote Procedure Calls in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

## Source Outline

1. Remote Procedure Calls
2. Types of RPC
3. Structure of an RPC
4. Create an RPC
5. Execute an RPC
6. Unicast Versus Multicast
7. Matrix of RPC Execution
8. Server RPC
9. Client RPC
10. Remote RPC
11. Net Multicast RPC
12. Reliability
13. Specify RPC Reliability
14. Send Policy
15. Bunch
16. Server RPC Validation
17. Add a Validation Implementation
18. RPCs in Blueprint
19. Create a Blueprint RPC
20. Execute a Blueprint RPC

## Technical Record

### Types of RPC
- RPC direction and execution depend on the declaring actor, its owning connection, and whether the call is server, client, remote, or multicast.

### Matrix of RPC Execution
- Use Epic's execution matrix to verify call site, actor ownership, and destination before treating an RPC as a valid cross-network message.

### Reliability
- Reliability changes delivery guarantees and ordering pressure; transient gameplay and cosmetic events should not be made reliable by default.

### Server RPC Validation
- A server RPC is client intent at a trust boundary, so the authority must validate state, permissions, and parameters before mutation.

## Commands and Configuration

No command or configuration block is present on this source page.

## Constraints and Feature Status

No platform, feature-status, or compatibility constraint is present on this source page.

## Related Official Sources

No related official source was retained.
