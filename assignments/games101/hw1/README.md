# GAMES101 HW1 — model, view, projection, and wireframe rasterization

This copy of the official Assignment 1 starter implements the Z-axis model
rotation, OpenGL-style perspective projection, and the bonus Rodrigues
arbitrary-axis rotation. Near and far camera-space planes map to NDC `-1` and
`+1`, respectively.

The deterministic `--probe` path evaluates the matrices analytically and
rasterizes a barycentric-color triangle to `rotated_triangle.ppm`.

```sh
cmake -S . -B ../../_verification/games101/build/hw1 -DGAMES101_HEADLESS=ON
cmake --build ../../_verification/games101/build/hw1
ctest --test-dir ../../_verification/games101/build/hw1 --output-on-failure
../../_verification/games101/build/hw1/bin/Rasterizer --probe
```

Configure with `GAMES101_HEADLESS=OFF` to build the copied OpenCV/Eigen viewer as
`RasterizerOfficial`; dependencies are resolved with `find_package` at the
native Homebrew prefix.
