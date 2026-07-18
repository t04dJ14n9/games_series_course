# HW3 — free-boundary LSCM plus mean-value interior solve

## Algorithm

Two far-apart boundary vertices remove translation, rotation, and scale from a
least-squares Cauchy–Riemann system assembled in per-triangle tangent frames.
The normal-equation residual certifies the two-pin LSCM optimum. Its unpinned
boundary coordinates are retained; positive mean-value coordinates then solve
the interior, providing an injective harmonic map for a convex free boundary.

## Run

Use the shared portable pytest gate and the recovered `cathead.obj` runner in
the top-level README. The CMake/CTest target is a limited formula smoke and does
not claim a second LSCM/MVC implementation.

## Verification

The tests require exactly two pins, small LSCM optimality and MVC residuals,
positive areas, a visibly non-circular boundary, and lower 90th-percentile
conformal stretch than fixed-circle uniform Tutte.

## Limitations

Highly non-convex LSCM boundaries can overlap; the implementation detects this
and uses the mesh's free best-fit tangent projection before the MVC solve.
