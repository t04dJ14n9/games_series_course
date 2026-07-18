# HW9 — quadric-error mesh simplification

[Official prompt (pinned upstream)](https://github.com/Ubpa/GAMES102/blob/d26146cba6bdff436c0e8ae9b1848d188d3c3cb8/homeworks/hw9/README.md)

Each face plane contributes the rank-one quadric `p p^T` to its three
vertices; open-boundary edges receive perpendicular constraint planes.  Every
edge candidate minimizes the summed endpoint quadric over the solvable optimum,
both endpoints, and the midpoint.  Before collapse, the implementation checks
the manifold link condition, boundary compatibility, duplicate faces,
edge incidence at most two, nonzero area, and orientation preservation.
Quadrics accumulate through accepted collapses and indices are compacted once
the target is reached.

Implementation: `src/games102/mesh.py`.  The representative result is
[hw9_qem_simplified.obj](../results/hw9_qem_simplified.obj), visualized in
[hw9_qem_simplified.png](../results/hw9_qem_simplified.png).

```bash
uv run --project assignments/games102 --with pytest pytest \
  assignments/games102/tests/test_games102.py::test_hw9_qem_reaches_target_with_finite_manifold_indices -q
```

The oracle requires the requested face band, finite compact vertices, valid
indices, and no duplicate unoriented triangles.
