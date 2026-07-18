# HW3 — parameterized planar curve fitting

[Official prompt (pinned upstream)](https://github.com/Ubpa/GAMES102/blob/d26146cba6bdff436c0e8ae9b1848d188d3c3cb8/homeworks/hw3/README.md)

An ordered planar point sequence is assigned scalar knots using three rules:
equal increments (uniform), segment length (chord), or square-root segment
length (centripetal).  After normalizing cumulative increments to `[0,1]`, a
natural cubic spline is solved independently for each coordinate against the
same parameter.  Evaluating at the knots therefore reproduces every input
point while the knot spacing controls overshoot and speed.

Implementation: `src/games102/curves.py`.  The three fits are compared in
[hw3_parameterizations.png](../results/hw3_parameterizations.png).

```bash
uv run --project assignments/games102 --with pytest pytest \
  assignments/games102/tests/test_games102.py::test_hw3_parametric_curve_interpolates_ordered_points_for_three_parameterizations -q
```

The oracle checks strictly increasing knots and interpolation for all three
parameterizations.  Interactive input can wrap this model without changing
the tested numerical core.
