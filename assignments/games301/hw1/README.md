# HW1 — Tutte and Floater disk parameterization

## Algorithm

The single oriented boundary loop is mapped by cumulative 3D edge length to a
unit circle. Interior coordinates solve `u_i = sum_j w_ij u_j` independently in
x and y. Uniform weights use `1/degree`; Floater weights use positive mean-value
coordinates `(tan(alpha_prev/2)+tan(alpha_next/2))/|e_i|`, normalized per vertex.

## Run

Run the portable suite with `uv run --with pytest --with numpy --with pillow
pytest assignments/games301/tests -q`. The top-level GAMES301 README also gives
the deterministic command for the recovered official `cathead.obj`. The Eigen
C++ target under `assignments/games301/original` is only a formula smoke.

## Verification

Tests require a 24-vertex simple boundary, unit-radius boundary coordinates,
strictly positive triangle areas, sub-`1e-9` harmonic residuals, positive
normalized Floater weights, and distinct uniform/Floater maps.

## Limitations

Tutte injectivity requires a topological disk, a convex boundary polygon, and
positive weights. Multiple boundaries and non-manifold one-rings are rejected.
