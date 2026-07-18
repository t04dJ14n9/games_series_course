# Setting Up Dedicated Servers in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

> Source: https://dev.epicgames.com/documentation/en-us/unreal-engine/setting-up-dedicated-servers-in-unreal-engine
> Collected: 2026-07-17
> Published: Unknown
> Unreal Engine: 5.8
> Category: Tutorials and Examples
> Scope: taxonomy
> Consumed by: [Ue58 Dedicated Server Handbook](../../../wiki/unreal-engine/ue58-dedicated-server-handbook.md), [Ue58 Build Cook Package Run](../../../wiki/unreal-engine/ue58-build-cook-package-run.md)

## Version Evidence

title: Setting Up Dedicated Servers in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community

## Source Outline

1. Setting Up Dedicated Servers
2. Overview
3. Dedicated Server
4. Tutorial
5. Configure Lyra
6. Set Server Default Map
7. Change Number of Bots
8. Build
9. Server
10. Client
11. Cook
12. Server Content
13. Client Content
14. Test
15. Start the Dedicated Server
16. Connect Clients to Dedicated Server
17. Extend the Multiplayer Experience
18. Lyra Sample
19. Expand Gameplay

## Technical Record

### Overview
- The server moderates the true game state; clients control autonomous proxies and display replicated approximations.

### Dedicated Server
- A dedicated host is headless and has no local participant, removing host-player advantage and presentation work.

### Tutorial
- The Lyra procedure requires an Unreal Engine source build and a C++ project before producing Server and Client targets.

### Cook
- Building target executables is not enough: server and client content must be cooked for their respective targets before launch.

### Start the Dedicated Server
- The local example listens on loopback port 7777 by default; changing the server port requires the same port in each client destination.

### Extend the Multiplayer Experience
- The walkthrough stops at local validation; internet discovery, frontend flow, deployment, and expanded gameplay remain production work.

## Commands and Configuration

### Launch the dedicated server
```text
./Binaries/Win64/<PROJECT_NAME>Server.exe -log
```

### Select the server port
```text
-port=<PORT_NUMBER>
```

### Connect a local client
```text
./Binaries/Win64/<PROJECT_NAME>Client.exe 127.0.0.1:7777 -WINDOWED -ResX=800 -ResY=450
```

## Constraints and Feature Status

- Epic's File Explorer, Visual Studio, Platforms > Windows, Win64, WindowsServer, WindowsClient, and .exe workflow is Windows/Visual Studio-specific; use platform-appropriate build, cook, and launch tooling elsewhere.

## Related Official Sources

No related official source was retained.
