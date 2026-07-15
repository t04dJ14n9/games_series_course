# GAMES101 HW6 — robust slabs and BVH traversal

This official starter copy implements a parallel-ray-safe slab test, recursive
nearest-hit BVH traversal, complete triangle intersection records, and camera
ray emission. The headless oracle builds a median-split BVH over 64 spheres and
compares every one of 289 rays against exhaustive search, including hit IDs and
distances, while counting primitive tests.

```sh
cmake -S . -B ../../_verification/games101/build/hw6 -DGAMES101_HEADLESS=ON
cmake --build ../../_verification/games101/build/hw6
ctest --test-dir ../../_verification/games101/build/hw6 --output-on-failure
../../_verification/games101/build/hw6/bin/Raytracing --probe
```

The PPM hit-map and metrics are reproducible. Configure without headless mode
to build the copied course scene as `RaytracingOfficial`.
