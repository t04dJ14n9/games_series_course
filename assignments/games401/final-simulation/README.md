# GAMES401 final — deterministic PeriDyno elastic scene

## Algorithm

The original scene connects a PeriDyno `ElasticBody` to a `StaticBoundary` and
renders its points with the OpenGL module. A controlled `SceneGraph` scales the
simulation timestep and exposes pause/reset behavior. The portable reference
uses unit-mass central bonds, velocity Verlet integration, exponential damping,
gravity, floor projection, restitution, and tangential friction.

For each bond, `f = k (|x_j-x_i|-L_ij) direction` is accumulated as equal and
opposite forces. This preserves linear momentum and center-of-mass motion in the
undamped/free case; velocity Verlet keeps the tested energy drift below one
percent. Impact restitution and friction are applied once, either when
penetration is projected or when a completed step lands exactly on the floor
with inward normal velocity. After the second Verlet half-step, projected
contacts are clamped if forces point them inward again; separating contacts are
left free.

For unit masses, reported total mechanical energy is
`K + U_elastic + U_gravity`, where
`U_gravity = -sum_i(gravity dot position_i)`. This gravity-aware total decreases
in the damped, inelastic contact scene.

## Run

Run `../verify_nvidia.sh` on an NVIDIA CUDA host. The script verifies a fresh
official pinned checkout inside a disposable source/build tree. The interactive
executable is `GAMES401_Final`; Space pauses/resumes and N single-steps through
the stock GLFW window. `--paused`, `--reset`, `--time-scale=VALUE`, and `--smoke`
provide scriptable controls.

## Verification

The portable gate stress-tests deterministic momentum, center of mass,
gravity-aware energy, damping, contact complementarity, pause, reset, and
time-scale behavior. It also checks the real PeriDyno
`SceneGraph`/`ElasticBody`/`StaticBoundary` integration and regenerates visual
and JSON evidence byte-identically.

## Limitations

PeriDyno's course snapshot requires CUDA and an NVIDIA GPU. Apple Silicon has no
CUDA runtime, so the original build and scene smoke are external and are not
reported as locally passed.
