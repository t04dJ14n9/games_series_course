# HW1 — four data-fitting methods

[Official prompt (pinned upstream)](https://github.com/Ubpa/GAMES102/blob/d26146cba6bdff436c0e8ae9b1848d188d3c3cb8/homeworks/hw1/README.md)

For samples `(x_j, y_j)`, polynomial interpolation solves the square
Vandermonde system `V a = y`.  Gaussian interpolation uses columns
`exp(-(x-x_i)^2/(2 sigma^2))` plus a bias; because the prompt intentionally
has one extra unknown, the implementation selects the deterministic
minimum-norm interpolant.  Approximation uses the normal equations
`(V^T V + lambda R)a = V^T y`, with `R[0,0]=0` so the intercept is not
penalized.  `lambda=0` is least squares and `lambda>0` is ridge regression.

Implementation: `src/games102/fitting.py`.  The comparison plot uses the same
points for all four methods and distinct curve colors:
[result](../results/hw1_fitting_comparison.png).

```bash
uv run --project assignments/games102 --with pytest pytest \
  assignments/games102/tests/test_games102.py::test_hw1_four_fitting_methods_interpolate_or_reduce_the_objective -q
```

The portable test checks exact interpolation, least-squares objective
reduction, and ridge coefficient shrinkage.  Utopia/DirectX execution is a
separate Windows-only lane.
