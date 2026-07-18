# Downloading Source Code in Unreal Engine. | Unreal Engine 5.8 Documentation | Epic Developer Community

> Source: https://dev.epicgames.com/documentation/en-us/unreal-engine/downloading-source-code-in-unreal-engine
> Collected: 2026-07-17
> Published: Unknown
> Unreal Engine: 5.8
> Category: Companion: Unreal Engine source access and source builds
> Scope: explicit_companion
> Consumed by: [Ue58 Dedicated Server Handbook](../../../wiki/unreal-engine/ue58-dedicated-server-handbook.md), [Ue58 Build Cook Package Run](../../../wiki/unreal-engine/ue58-build-cook-package-run.md)

## Version Evidence

title: Downloading Source Code in Unreal Engine. | Unreal Engine 5.8 Documentation | Epic Developer Community

## Source Outline

1. Downloading Unreal Engine Source Code from GitHub
2. Accessing Unreal Engine Source Code on GitHub
3. Source Code Branches
4. Release Branch
5. Main Branch
6. Downloading the Source Code
7. Additional target platforms
8. Licensing and Contribution
9. Next Steps
10. Footnotes

## Technical Record

### Accessing Unreal Engine Source Code on GitHub
- Repository access is tied to an Epic account, an authorized GitHub account, and acceptance of the Unreal Engine license terms.

### Release Branch
- The release branch tracks the current tested public release and is the stable starting point for a version-bound project.

### Main Branch
- ue5-main contains active development, may fail to build, and can move beyond compatibility with the current public release.

### Downloading the Source Code
- After cloning or extracting source, the setup script obtains binary dependencies and prerequisites, then project-file generation creates the build workspace.

### Licensing and Contribution
- Use, forks, and contributions remain governed by the Unreal Engine EULA and the account permissions that grant repository access.

## Commands and Configuration

### Fetch source dependencies
```bat
Setup.bat
```

### Generate the Visual Studio workspace
```bat
GenerateProjectFiles.bat
```

## Constraints and Feature Status

- The retained .bat commands are Windows and Visual Studio examples.
- Android support is downloaded by the setup script when an Android NDK is already installed.
- PlayStation and Xbox source development is conditional on registered developer access from the respective platform vendors.
- iOS source development requires a Mac host.

## Related Official Sources

No related official source was retained.
