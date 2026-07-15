# GAMES101 HW4 — de Casteljau Bézier evaluation

The recursive placeholder in the official OpenCV starter is replaced with the
iterative form of de Casteljau's algorithm. It handles any control-point count,
and the viewer draws the curve with distance-based antialiasing.

The headless oracle compares 1001 cubic samples against the Bernstein
polynomial, checks a quadratic hand case, and writes an antialiased PPM render.

```sh
cmake -S . -B ../../_verification/games101/build/hw4 -DGAMES101_HEADLESS=ON
cmake --build ../../_verification/games101/build/hw4
ctest --test-dir ../../_verification/games101/build/hw4 --output-on-failure
../../_verification/games101/build/hw4/bin/BezierCurve --probe
```

Configure without headless mode for the original click-to-place OpenCV viewer.
