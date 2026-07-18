# HW0 — a deterministic Taichi particle program

This open warm-up is a deliberately small data-oriented simulation: particles move in
a unit box and collide elastically with its walls. `simulation.py` is the deterministic
NumPy oracle; `taichi_app.py` stores the same state in Taichi fields and advances it in a
kernel on Metal or CPU. Run the replay with:

```sh
python3 assignments/games201/hw0-taichi/main.py
uv run --with taichi --with numpy python assignments/games201/hw0-taichi/taichi_app.py --arch gpu --headless
```

## Derivation

Between collisions, `x(t+h)=x(t)+h v`. At a wall with unit normal `n`, a perfectly
elastic collision applies `v' = v - 2(v·n)n`; in an axis-aligned box this only negates
one velocity component. No force or damping acts, so `E = 1/2 Σ ||v||²` is invariant.
The structure-of-arrays Taichi fields keep position and velocity ownership explicit;
each kernel invocation is one fixed simulation boundary.

## Integration into a game-engine loop

Accumulate wall-clock time, execute zero or more fixed `1/240 s` steps, then interpolate
only presentation state. A dedicated server would own the authoritative position,
velocity, tick, and seed, while clients receive snapshots. That resembles a backend
service owning a database row, except state is hot, mutable, and advanced continuously.
Record input plus seed at each tick for replay; never let render-frame cadence mutate
simulation state.

Taichi's field layout is the data store and a kernel is a bulk transaction over it.
Metal and CPU can schedule particles differently, so cross-backend replay should compare
well-defined metrics/tolerances even when a bit-identical portable oracle is also kept.

## Verification

The tests check deterministic histories, containment, nontrivial motion, two-dimensional
spread, and energy drift. The native lane records the Taichi version, selected arch,
energy, displacement, and a final-frame hash. These metrics are the simulation equivalent
of service telemetry: they make a bad tick observable rather than relying on a screenshot.

## Failure modes

- Variable `dt` makes collision and replay results depend on rendering load.
- Clamping a particle without reflecting velocity leaks energy and can pin it to a wall.
- Kernel-side random calls make results depend on parallel scheduling.
- Shared ownership between renderer and simulation introduces races and partial snapshots.
- Comparing only a picture hides NaNs, energy drift, and state that escaped the domain.
