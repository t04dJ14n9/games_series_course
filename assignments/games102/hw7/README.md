# HW7 — global minimal surface and harmonic parameterization

[Official prompt (pinned upstream)](https://github.com/Ubpa/GAMES102/blob/d26146cba6bdff436c0e8ae9b1848d188d3c3cb8/homeworks/hw7/README.md)

For every interior vertex, the uniform Laplacian equation is assembled as
`degree(i) x_i - sum_j x_j = 0`; boundary neighbors move to the right-hand
side and SciPy solves the sparse system for all coordinate columns.  The same
matrix produces parameterization after the single boundary loop is traversed
and mapped by chord length to a convex circle.  Positive Tutte weights and the
convex boundary prevent triangle inversion on a disk topology.

Implementation: `src/games102/mesh.py`.  Results:
[flattened OBJ](../results/hw7_global_minimal.obj) and
[UV triangulation](../results/hw7_parameterization.png).

```bash
uv run --project assignments/games102 --with pytest pytest \
  assignments/games102/tests/test_games102.py::test_hw7_global_minimal_surface_and_harmonic_parameterization_are_valid -q
```

The test requires fixed boundaries, zero reconstructed height, finite UVs,
and one consistent nonzero orientation for every parameter triangle.
