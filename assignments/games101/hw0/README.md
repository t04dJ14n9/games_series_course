# GAMES101 HW0 — vectors, matrices, and homogeneous transforms

This directory is a copy of the official `pa0.zip` starter. `main.cpp` completes
the starter's matrix exercises and applies the requested transform to `(2,1)`:
the homogeneous matrix is `T(1,2) R(45°)`, because column-vector operations are
evaluated right-to-left.

## Build and verify

```sh
cmake -S . -B ../../_verification/games101/build/hw0 -DGAMES101_HEADLESS=ON
cmake --build ../../_verification/games101/build/hw0
ctest --test-dir ../../_verification/games101/build/hw0 --output-on-failure
../../_verification/games101/build/hw0/bin/Transformation --probe
```

The probe writes `metrics.json` and a transform-vector PPM diagram under the shared verification directory. For the
original Eigen demonstration, configure with `-DGAMES101_HEADLESS=OFF`; CMake
locates Apple-Silicon Eigen through `find_package(Eigen3)`.
