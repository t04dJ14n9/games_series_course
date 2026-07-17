# Understanding Networked Movement in the Character Movement Component for Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

> Source: https://dev.epicgames.com/documentation/en-us/unreal-engine/understanding-networked-movement-in-the-character-movement-component-for-unreal-engine
> Collected: 2026-07-17
> Published: Unknown
> Unreal Engine: 5.8
> Category: Companion: Networked Movement in Character Movement Component
> Scope: explicit_companion
> Consumed by: [Ue58 Authority Replication Rpcs](../../../wiki/unreal-engine/ue58-authority-replication-rpcs.md)

## Version Evidence

title: Understanding Networked Movement in the Character Movement Component for Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

## Source Outline

1. Networked Movement in the Character Movement Component
2. Basics of Character Movement
3. PerformMovement and Movement Physics
4. Movement Replication Summary
5. Replicated Character Movement In-Depth
6. Local Movement on the Owning Client
7. Building Client Prediction Data
8. Reproducing Server Corrections
9. Performing and Recording Movement
10. Submitting Moves to the Server
11. Evaluating Movement on the Server
12. Building Server Prediction Data
13. Verifying Client Timestamp
14. Calculating Delta Time
15. Evaluating the Move
16. Handling Client Error and Corrections
17. Determining if Adjustments Are Necessary
18. Sending Client Adjustments or ACKing Moves
19. Receiving Client Adjustments on Autonomous Proxies
20. Replicating Movement to Simulated Proxies
21. Storing Replicated Movement Information
22. Ticking Movement on Simulated Proxies
23. Performing Simulated Movement
24. Network Smoothing
25. Special Movement Cases
26. Teleporting a Character in Multiplayer
27. Using Custom Movement Modes
28. Replicating Special Case Movement with Root Motion
29. From AnimMontages
30. From Root Motion Sources
31. Customizing Networked Character Movement
32. Extending Saved Move Data
33. Accessing Extended Move Data

## Technical Record

### Movement Replication Summary
- The autonomous proxy predicts local movement, submits saved moves, and later consumes authoritative acknowledgements or corrections.

### Evaluating Movement on the Server
- The server reconstructs and evaluates client movement using authoritative timing and state before deciding whether an adjustment is required.

### Handling Client Error and Corrections
- When client and server states diverge beyond the accepted policy, the authority returns an adjustment that the owning client applies and smooths.

### Replicating Movement to Simulated Proxies
- Other clients observe replicated authoritative movement through simulated proxies rather than running the owning client's prediction path.

## Commands and Configuration

No command or configuration block is present on this source page.

## Constraints and Feature Status

- Deprecated
- Compatible client and server builds are required when evaluating serialized movement and corrections.
- The extracted source contains a Deprecated marker; verify the specifically marked API or example before adopting it.

## Related Official Sources

No related official source was retained.
