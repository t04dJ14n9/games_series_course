# Using Lyra With Epic Online Services in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

> Source: https://dev.epicgames.com/documentation/en-us/unreal-engine/using-lyra-with-epic-online-services-in-unreal-engine
> Collected: 2026-07-17
> Published: Unknown
> Unreal Engine: 5.8
> Category: Companion: Epic Online Services with Lyra
> Scope: explicit_companion
> Consumed by: [Ue58 Sessions Eos Common User Lyra](../../../wiki/unreal-engine/ue58-sessions-eos-common-user-lyra.md)

## Version Evidence

title: Using Lyra With Epic Online Services in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

## Source Outline

1. Using Lyra With Epic Online Services
2. Epic Online Services Product Setup
3. Installing and Configuring Lyra
4. Testing EOS in an Editor Build
5. Packaging LyraGameEOS
6. Next Steps

## Technical Record

### Epic Online Services Product Setup
- Local Lyra testing needs an EOS product, sandbox and deployment, a client policy, credentials, and Epic Account Services only when that authentication path is used.

### Installing and Configuring Lyra
- The workflow uses source-built Unreal Engine, places Lyra in the engine sample tree, and fills a private custom EOS configuration from portal-assigned values.

### Testing EOS in an Editor Build
- Development authentication is tested with the EOS tool, distinct player credentials, the EOS custom configuration, and more than one game instance.

### Packaging LyraGameEOS
- The LyraGameEOS target embeds the custom EOS configuration in a source-build packaging path after editor validation succeeds.

### Next Steps
- A working sample is a development base, not publishing approval; production release still requires platform, store, brand, security, and publisher processes.

## Commands and Configuration

### Launch with the EOS custom configuration
```text
-game -customconfig=EOS
```

## Constraints and Feature Status

No platform, feature-status, or compatibility constraint is present on this source page.

## Related Official Sources

No related official source was retained.
