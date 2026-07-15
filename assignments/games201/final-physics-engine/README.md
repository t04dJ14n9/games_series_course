# Final — deterministic 2D MLS-MPM physics engine

This final project implements a compact elastic body with Moving Least Squares Material
Point Method. `mpm.py` is a float64 deterministic reference based on the course's
`mpm88.py`; `taichi_app.py` is the modern field/kernel execution lane for Metal or CPU.

```sh
python3 assignments/games201/final-physics-engine/main.py --verify
uv run --with taichi --with numpy python assignments/games201/final-physics-engine/taichi_app.py --arch gpu --headless
```

## Derivation

Quadratic B-splines provide nonnegative weights whose 3×3 tensor-product stencil sums to
one. P2G deposits particle mass and momentum, plus elastic stress and the APIC/MLS affine
velocity `C`. Active grid nodes divide momentum by mass, apply gravity and boundaries,
then G2P interpolates a new velocity and gradient. Positions advance by `x'=x+h v'` and
material state evolves as `F'=(I+hC')F`. Corotated elasticity uses the rotation from
`F=R S` and the Jacobian `J=det F`; therefore this is a material simulation, not a
ballistic particle renderer.

Partition of unity preserves deposited mass. The affine field improves angular momentum
and low-dissipation motion compared with plain PIC, while `F` is the state from which
stress and volume change are observed.

## Integration into a game-engine loop

Run a fixed number of MPM substeps inside one authoritative physics tick. The physics
world owns particle, grid, affine, and deformation state; the grid is scratch memory and
must be cleared at each substep. Publish an immutable render snapshot after the tick.
For a networked game, replicate gameplay-relevant aggregates rather than thousands of
particles unless the effect itself is authoritative.

A backend engineer can view each tick as an event-sourced transition: `(state,input,dt)`
must produce the next state. Store seed, build/version, inputs, mass, energy, determinant
bounds, and frame hash for replay and debugging. Determinism gives a powerful incident
tool, but GPU atomic order may require tolerance-based cross-backend verification.

## Verification

The fixed suite checks B-spline partition of unity, complete P2G/grid/G2P movement, finite
position/velocity/deformation histories, mass conservation, determinant bounds, nontrivial
motion, and exact repeatability of the portable lane. The native Taichi run records arch,
version, displacement, volume change, and a frame hash.

## Failure modes

- Forgetting to clear grid mass/momentum leaks state between substeps.
- Dividing inactive grid nodes by zero introduces NaNs that quickly poison every particle.
- Dropping `C` turns MLS/APIC transfer into a more dissipative PIC variant.
- Updating positions with the old velocity or omitting `F` evolution breaks the method.
- A stencil outside the grid loses mass unless boundaries or padding keep support valid.
- Variable time steps change stability and make authoritative replay unreliable.
- Visual inspection alone cannot detect mass drift or inverted `det F`.
