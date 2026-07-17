# Common User Plugin in Unreal Engine for Lyra Sample Game | Unreal Engine 5.8 Documentation | Epic Developer Community

> Source: https://dev.epicgames.com/documentation/en-us/unreal-engine/common-user-plugin-in-unreal-engine-for-lyra-sample-game
> Collected: 2026-07-17
> Published: Unknown
> Unreal Engine: 5.8
> Category: Companion: Common User
> Scope: explicit_companion
> Consumed by: [Ue58 Sessions Eos Common User Lyra](../../../wiki/unreal-engine/ue58-sessions-eos-common-user-lyra.md)

## Version Evidence

title: Common User Plugin in Unreal Engine for Lyra Sample Game | Unreal Engine 5.8 Documentation | Epic Developer Community

## Source Outline

1. Common User Plugin
2. Common User Plugin
3. Design Philosophy
4. Installing the Plugin
5. Using the Online Services Plugin
6. Lyra and Common User
7. Plugin Subsystems
8. Common User Subsystem
9. User Initialization Flow
10. Requesting User Initialization
11. Other Operations
12. Common Session Subsystem
13. Requesting Session Initialization

## Technical Record

### Design Philosophy
- Common User layers game-oriented login, controller, permission, and hosting flows over lower-level online-provider interfaces.

### Using the Online Services Plugin
- Common User defaults to Online Subsystem v1; a build switch plus engine configuration opts the plugin into Online Services v2.

### Common User Subsystem
- UCommonUserSubsystem owns local-user identification, authentication, permission checks, and initialization state before profile-bound or online features begin.

### User Initialization Flow
- Initialization accounts for platform identity, controller pairing, local profile selection, online login, privileges, and final user readiness.

### Common Session Subsystem
- UCommonSessionSubsystem provides create, search, join, and host operations over sessions or lobbies before Unreal networking connects the game instances.

## Commands and Configuration

### Enable Online Services v2
```ini
[/Script/Engine.OnlineEngineInterface]
bUseOnlineServicesV2=true
```

### Select the Lyra EOS custom configuration
```text
-customconfig=EOS
```

## Constraints and Feature Status

- Experimental
- Beta
- Common User can integrate with the Experimental Online Services interface; that Online Services plugin is Beta and is not the default backend.

## Related Official Sources

No related official source was retained.
