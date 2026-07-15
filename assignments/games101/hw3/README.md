# GAMES101 HW3 — interpolation and fragment shading

This official starter copy completes perspective/depth-aware triangle
rasterization, color/normal/UV/view-position interpolation, texture lookup,
Blinn–Phong lighting, tangent-space bump mapping, and displacement mapping.
The copied rasterizer preserves each post-projection clip `w` and applies
`(alpha*a0/w0 + beta*a1/w1 + gamma*a2/w2) /
(alpha/w0 + beta/w1 + gamma/w2)` to every per-vertex attribute.  A native
CTest feeds the starter a non-uniform-`w` triangle and independently checks
color, normal, UV, and view-position values.

The deterministic harness samples the same lighting equations at known inputs
and emits five independent PPM renders: normal, Phong, texture, bump, and
displacement. Each is generated from per-pixel surface normals rather than a
placeholder image.

```sh
cmake -S . -B ../../_verification/games101/build/hw3 -DGAMES101_HEADLESS=ON
cmake --build ../../_verification/games101/build/hw3
ctest --test-dir ../../_verification/games101/build/hw3 --output-on-failure
../../_verification/games101/build/hw3/bin/ShaderLab --probe
```

The original model application is available as `ShaderLabOfficial` when
configured without headless mode and linked through CMake's Eigen/OpenCV
packages. Its Phong render and the non-uniform-`w` starter regression are both
registered native CTests.
