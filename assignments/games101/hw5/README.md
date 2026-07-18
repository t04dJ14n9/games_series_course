# GAMES101 HW5 — primary rays and triangle intersections

The copied ray-tracing starter now derives centered camera rays from pixel
coordinates and implements the two-sided Möller–Trumbore triangle test with
parallel, barycentric-range, and behind-camera rejection.

The probe validates known hit/miss cases and renders a small ray-traced scene
containing a lit sphere and a triangle.

```sh
cmake -S . -B ../../_verification/games101/build/hw5 -DGAMES101_HEADLESS=ON
cmake --build ../../_verification/games101/build/hw5
ctest --test-dir ../../_verification/games101/build/hw5 --output-on-failure
../../_verification/games101/build/hw5/bin/Raytracing --probe
```

Disable headless mode to build and run the official recursive Whitted renderer
as `RaytracingOfficial`; it has no third-party runtime dependency.
