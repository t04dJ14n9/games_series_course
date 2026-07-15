# GAMES101 final — authoritative dedicated-server visualizer

The official final brief permits a self-selected graphics project. This project
visualizes the boundary between a game backend's authoritative simulation and
the client's presentation timeline—the most useful bridge from request/response
backend work to real-time networking.

## Architecture

The server advances at a fixed 20 Hz tick and emits monotonically sequenced
snapshots. The client stores only newer snapshots, renders between known states
with interpolation, permits 100 ms of velocity extrapolation, and rejects late
or reordered packets. A predicted client state is reconciled toward a newly
arrived authoritative state. The same input/tick log is replayed twice and
hashed with FNV-1a to detect nondeterminism.

These mechanisms map to familiar backend concepts:

- a snapshot sequence is a per-entity monotonic version/offset;
- the interpolation buffer is a bounded read model over delayed events;
- reconciliation is optimistic execution followed by conflict repair;
- replay hashing is deterministic event-sourcing validation;
- the fixed tick is the authoritative transaction clock, independent of frame rate.

## Build and verify

```sh
cmake -S . -B ../../_verification/games101/build/final -DGAMES101_HEADLESS=ON
cmake --build ../../_verification/games101/build/final
ctest --test-dir ../../_verification/games101/build/final --output-on-failure
../../_verification/games101/build/final/bin/ServerVisualizer --probe
```

The 800×450 PPM shows authoritative motion (green), buffered interpolation
(blue), extrapolation (orange), reconciliation (purple), accepted snapshots
(white), and a discarded late packet (red). `metrics.json` records the numerical
oracle. `Final_Project.pdf` is the immutable copied course brief.
