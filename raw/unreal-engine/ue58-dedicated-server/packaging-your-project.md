# Packaging Your Project | Unreal Engine 5.8 Documentation | Epic Developer Community

> Source: https://dev.epicgames.com/documentation/en-us/unreal-engine/packaging-your-project
> Collected: 2026-07-17
> Published: Unknown
> Unreal Engine: 5.8
> Category: Companion: cooking and packaging
> Scope: explicit_companion
> Consumed by: [Ue58 Build Cook Package Run](../../../wiki/unreal-engine/ue58-build-cook-package-run.md), [Ue58 Deployment Operations Replays Security](../../../wiki/unreal-engine/ue58-deployment-operations-replays-security.md)

## Version Evidence

title: Packaging Your Project | Unreal Engine 5.8 Documentation | Epic Developer Community

## Source Outline

1. Packaging Unreal Engine Projects
2. What is Packaging?
3. Supported Target Platforms
4. Additional Software
5. How Does Packaging Work?
6. Build Operations
7. Cooking Content
8. Pak Files and Pak File Chunking
9. Let’s Cook Content
10. Cooking by the Book
11. Cooking on the Fly
12. Build Configurations
13. Packaging Settings
14. Let's Package a Project
15. Before You Begin
16. Setting a Game Default Map
17. Setting a Build Configuration
18. Creating a Packaged Project
19. (Optional) Canceling the Packaging Process
20. (Optional) Debugging Packaging Errors
21. The Output Log
22. The Message Log
23. Running and Exiting Your Executable
24. Using the Unreal Automation Tool
25. Using the Project Launcher
26. Project Distribution
27. Additional Information

## Technical Record

### Additional Software
- Windows and macOS packaging need no extra host software, whereas console delivery requires a source-built engine and the platform holder's development access.

### How Does Packaging Work?
- Packaging orchestrates separate build, cook, stage, package, deploy, and run operations; each operation can also support an independent development workflow.

### Cooking Content
- A cook transforms authoring assets into platform-consumable data, follows their dependencies, and emits optimized non-editor content.

### Cooking by the Book
- By-the-book cooking completes a selected content set ahead of execution, which suits repeatable staged or packaged builds.

### Cooking on the Fly
- On-the-fly cooking serves assets as a target requests them, favoring iteration over a self-contained deliverable.

### Build Configurations
- Preset choice balances instrumentation against optimization: iteration builds keep diagnostics, whereas the release preset produces player-facing binaries without console access.

### Using the Unreal Automation Tool
- UAT owns the combined build, cook, and run orchestration invoked by editor packaging; continuous integration may call the same automation layer.

## Commands and Configuration

No command or configuration block is present on this source page.

## Constraints and Feature Status

- When packaging for Windows, the workflow emits Windows-targeted artifacts and follows that platform's prerequisites.
- When packaging for iOS, platform-specific preparation and distribution requirements apply.
- Packaging produces content and executables compatible with the selected target platform.

## Related Official Sources

No related official source was retained.
