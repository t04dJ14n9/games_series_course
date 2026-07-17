# Unreal Engine Build Tool Target Reference | Unreal Engine 5.8 Documentation | Epic Developer Community

> Source: https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-engine-build-tool-target-reference
> Collected: 2026-07-17
> Published: Unknown
> Unreal Engine: 5.8
> Category: Prerequisite: build targets
> Scope: required_prerequisite
> Consumed by: [Ue58 Dedicated Server Handbook](../../../wiki/unreal-engine/ue58-dedicated-server-handbook.md), [Ue58 Build Cook Package Run](../../../wiki/unreal-engine/ue58-build-cook-package-run.md)

## Version Evidence

title: Unreal Engine Build Tool Target Reference | Unreal Engine 5.8 Documentation | Epic Developer Community

## Source Outline

1. Targets
2. Read-Only Properties
3. Read/Write Properties

## Technical Record

### Targets
- Unreal Build Tool targets describe the product being compiled: Game, Editor, Client, Server, or a standalone Program.

### Read-Only Properties
- TargetRules exposes resolved identity, platform, configuration, architecture, toolchain, plugin, and build-environment information for target logic to inspect.

### Read/Write Properties
- Writable rules control target type, linking, build settings, included modules and plugins, server or editor code, logging, checks, optimization, and platform-specific output.
- A dedicated Server target omits local client concerns through target rules rather than by passing a runtime-only launch flag.

## Commands and Configuration

No command or configuration block is present on this source page.

## Constraints and Feature Status

- Experimental
- Deprecated
- Several TargetRules switches are Experimental, and Deprecated settings remain only as migration aids; assess each before production use.
- DefaultBuildSettings can preserve backward-compatible defaults across engine upgrades.
- Linux process-priority control is opt-in because the project must guarantee the required environment setup.

## Related Official Sources

No related official source was retained.
