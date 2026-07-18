# Command-Line Arguments in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

> Source: https://dev.epicgames.com/documentation/en-us/unreal-engine/command-line-arguments-in-unreal-engine
> Collected: 2026-07-17
> Published: Unknown
> Unreal Engine: 5.8
> Category: Prerequisite: command-line arguments
> Scope: required_prerequisite
> Consumed by: [Ue58 Dedicated Server Handbook](../../../wiki/unreal-engine/ue58-dedicated-server-handbook.md), [Ue58 Build Cook Package Run](../../../wiki/unreal-engine/ue58-build-cook-package-run.md)

## Version Evidence

title: Command-Line Arguments in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

## Source Outline

1. Command-Line Arguments
2. Pass Command-Line Arguments
3. From the Command-Line
4. From the Editor
5. Game Arguments
6. Server Arguments
7. From an Executable Shortcut
8. Command-Line Arguments on Non-Desktop Platforms
9. Create Your Own Command-Line Arguments
10. Flags
11. Parse Flags
12. Key-Value Pairs
13. Parse Key-Value Pairs
14. Customize Engine Configuration from the Command-Line
15. Customize Console Commands from the Command-Line
16. Command-Line Arguments Reference
17. URL Parameters
18. Map Name
19. Server IP Address
20. Additional Parameters
21. Examples
22. Open Game with Map Located in Maps Directory
23. Open Game with Map Located Outside Maps Directory
24. Open Game in Unreal Editor with Map Located Outside Maps Directory
25. Connect a Game Client to a Dedicated Server
26. Flags and Key-Value Pairs
27. Read Command-Line Arguments from a File
28. Example
29. List of Available Command-Line Arguments

## Technical Record

### From the Command-Line
- Launch syntax places an optional map or server URL after the executable, followed by flags and key-value arguments.

### Server Arguments
- Editor-only server arguments become available when a separate server is launched outside single-process play; map, URL options, and process flags have distinct fields.

### Create Your Own Command-Line Arguments
- Custom switches have no effect unless project code reads them from FCommandLine and parses flags with FParse::Param or values with FParse::Value.

### Additional Parameters
- Map and server destinations accept question-mark URL options, while dash-prefixed process arguments remain outside the URL.

### Connect a Game Client to a Dedicated Server
- The local example launches an editor-hosted server on a selected map and port, then starts a second process whose URL is the loopback server address.

## Commands and Configuration

### General launch syntax
```text
<EXECUTABLE> [URL_PARAMETERS] [ARGUMENTS]
```

### Local dedicated server and client example
```text
UnrealEditor.exe MyGame.uproject /Game/Maps/BonusMaps/BonusMap.umap -server -port=7777 -log
UnrealEditor.exe MyGame.uproject 127.0.0.1:7777 -game -log
```

## Constraints and Feature Status

- The extracted local example contains consecutive server and client launches; execute them as separate processes.

## Related Official Sources

No related official source was retained.
