# HW6 — local minimal-surface relaxation

[Official prompt (pinned upstream)](https://github.com/Ubpa/GAMES102/blob/d26146cba6bdff436c0e8ae9b1848d188d3c3cb8/homeworks/hw6/README.md)

Edges occurring in exactly one triangle identify the open boundary.  Boundary
positions remain fixed; every free vertex is updated by a Jacobi step to the
mean of its one-ring neighbors.  Iteration stops at the requested limit or
when the squared uniform-Laplacian residual drops below tolerance.  This is
the local fixed-point form of the discrete harmonic/minimal-surface equation.

Implementation: `src/games102/mesh.py`.  The convergence trace is
[hw6_energy.png](../results/hw6_energy.png), and the resulting mesh is
[hw6_local_minimal.obj](../results/hw6_local_minimal.obj).

```bash
uv run --project assignments/games102 --with pytest pytest \
  assignments/games102/tests/test_games102.py::test_hw6_local_minimal_surface_keeps_boundary_and_decreases_energy -q
```

The oracle checks exact boundary preservation and at least a 100-fold residual
reduction.
