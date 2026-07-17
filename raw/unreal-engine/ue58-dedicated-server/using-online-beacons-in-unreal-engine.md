# Using Online Beacons in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

> Source: https://dev.epicgames.com/documentation/en-us/unreal-engine/using-online-beacons-in-unreal-engine
> Collected: 2026-07-17
> Published: Unknown
> Unreal Engine: 5.8
> Category: Network Multiplayer Programming
> Scope: taxonomy
> Consumed by: [Ue58 Authority Replication Rpcs](../../../wiki/unreal-engine/ue58-authority-replication-rpcs.md)

## Version Evidence

title: Using Online Beacons in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

## Source Outline

1. Online Beacons
2. Class Structure
3. Online Beacon
4. Online Beacon Client
5. Online Beacon Host
6. Online Beacon Host Object
7. Engine Example
8. Spawn Test Beacons
9. Process Flow of Test Beacons
10. Engine Configuration
11. Configuration Reference
12. Engine
13. Online Beacon
14. Online Beacon Client
15. Online Beacon Host
16. Implement an Online Beacon
17. Test Your Online Beacon Implementation
18. Debugging
19. Port
20. Network Driver
21. Logging
22. Resources
23. Ping Beacon Code
24. Ping Client
25. Ping Host
26. Ping Host Object
27. Game Mode Code
28. Character Blueprint

## Technical Record

### Online Beacons
- Beacons provide short, lightweight client-server exchanges without establishing a normal gameplay connection.

### Online Beacon Client
- The client owns a separate network driver; after connection, the paired beacon actors use ordinary replication and the server copy remains authoritative.

### Online Beacon Host
- The host listens through its own network driver and dispatches an incoming beacon by matching its registered host-object type.
- Address-and-port reuse can route packets ambiguously if another server shares the port, so it requires exclusive deployment planning.

### Test Your Online Beacon Implementation
- Testing needs a listen or dedicated server plus a standalone client, but the client does not open a gameplay connection to exercise the beacon.

## Commands and Configuration

### Beacon network configuration
```ini
[/Script/Engine.Engine]
	+NetDriverDefinitions=(DefName="BeaconNetDriver",DriverClassName="/Script/OnlineSubsystemUtils.IpNetDriver",DriverClassNameFallback="/Script/OnlineSubsystemUtils.IpNetDriver")

	[/Script/OnlineSubsystemUtils.OnlineBeacon]
	BeaconConnectionInitialTimeout=30.0
	BeaconConnectionTimeout=45.0

	;[/Script/OnlineSubsystemUtils.OnlineBeaconClient]
	;BeaconConnectionInitialTimeout=
	;BeaconConnectionTimeout=

	[/Script/OnlineSubsystemUtils.OnlineBeaconHost]
	ListenPort=8888
	bReuseAddressAndPort=false
	bAuthRequired=false
	MaxAuthTokenSize=1024
```

## Constraints and Feature Status

No platform, feature-status, or compatibility constraint is present on this source page.

## Related Official Sources

No related official source was retained.
