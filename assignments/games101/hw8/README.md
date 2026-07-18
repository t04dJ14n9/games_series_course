# GAMES101 HW8 — rope integration and constraints

The official rope starter now constructs masses/springs, applies Hooke and
gravity forces, integrates with damped Euler and Verlet, and projects excessive
spring stretch while preserving pinned nodes.

The copied viewer constructs 20 masses and 19 springs for each of its Euler and
Verlet ropes.  Verlet applies the assignment's exact `0.00005` damping
coefficient (`0.99995` inertial multiplier), while `rope.cpp` retains the
prompt-requested commented explicit-Euler ordering next to the selected damped
semi-implicit update.  A native contract CTest links the actual copied
`application.cpp` and `rope.cpp` and checks these requirements directly.

The deterministic harness compares explicit Euler, semi-implicit Euler, and
Verlet for 2000 fixed steps. Eight constraint iterations per step keep the
maximum stretch bounded; a separate undamped Verlet run demonstrates the
energy effect of damping. The selected render overlays all three final ropes.

```sh
cmake -S . -B ../../_verification/games101/build/hw8 -DGAMES101_HEADLESS=ON
cmake --build ../../_verification/games101/build/hw8
ctest --test-dir ../../_verification/games101/build/hw8 --output-on-failure
../../_verification/games101/build/hw8/bin/RopeSim --probe --steps 2000
```

Without headless mode, CMake locates system OpenGL, FreeType, GLEW, and GLFW and
builds the copied CGL application and viewer as `RopeSimOfficial`.  The normal
command opens the interactive viewer.  A bounded smoke mode exercises the same
window, OpenGL, application, Euler/Verlet, and CGL render loop and captures the
last framebuffer before exiting:

```sh
../../_verification/games101/build/native-hw8/bin/RopeSimOfficial \
  --smoke-frames 3 --screenshot ../../_verification/games101/original/hw8/viewer-smoke.ppm
```
