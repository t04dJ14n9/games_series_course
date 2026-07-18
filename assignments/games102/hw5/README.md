# HW5 — subdivision curves

[Official prompt (pinned upstream)](https://github.com/Ubpa/GAMES102/blob/d26146cba6bdff436c0e8ae9b1848d188d3c3cb8/homeworks/hw5/README.md)

Three stationary refinement rules are implemented.  Endpoint-preserving
Chaikin inserts the quarter and three-quarter cuts on every edge.  Uniform
cubic B-spline refinement alternates edge midpoints with the
`(1/8, 3/4, 1/8)` even mask.  The interpolatory four-point scheme keeps every
old point and inserts `(-1, 9, 9, -1)/16` in the interior, using midpoint end
rules for an open polygon.

Implementation: `src/games102/curves.py`.  One refinement level appears in
[hw5_subdivision.png](../results/hw5_subdivision.png).

```bash
uv run --project assignments/games102 --with pytest pytest \
  assignments/games102/tests/test_games102.py::test_hw5_three_subdivision_schemes_have_their_defining_properties -q
```

The oracle distinguishes approximating from interpolating behavior and checks
affine translation invariance.
