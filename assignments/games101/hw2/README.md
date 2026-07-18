# GAMES101 HW2 — filled triangles, depth, and supersampling

The copied starter now uses orientation-independent edge functions, a clamped
triangle bounding box, perspective-correct depth interpolation, and z-buffered
updates. The deterministic probe renders two overlapping triangles with a 2×2
sample grid, so fractional edge coverage and front-object visibility are
measured from real samples.

```sh
cmake -S . -B ../../_verification/games101/build/hw2 -DGAMES101_HEADLESS=ON
cmake --build ../../_verification/games101/build/hw2
ctest --test-dir ../../_verification/games101/build/hw2 --output-on-failure
../../_verification/games101/build/hw2/bin/Rasterizer --probe
```

The render and `metrics.json` are written under
`assignments/_verification/games101/results/hw2/`. Disable headless mode to
build the original Eigen/OpenCV viewer through Homebrew-aware `find_package`.
