# HW8 — bounded Lloyd CVT

[Official prompt (pinned upstream)](https://github.com/Ubpa/GAMES102/blob/d26146cba6bdff436c0e8ae9b1848d188d3c3cb8/homeworks/hw8/README.md)

The unit square is integrated by a deterministic regular grid of cell-center
samples.  Each sample is assigned to its nearest site, implicitly clipping the
Voronoi cells to the square.  Updating each nonempty site to the centroid of
its assigned samples exactly minimizes the discrete within-cell objective;
reassignment and repetition therefore form the standard Lloyd descent.

Implementation: `src/games102/cvt.py`.  Site motion and energy history are in
[hw8_lloyd_cvt.png](../results/hw8_lloyd_cvt.png).

```bash
uv run --project assignments/games102 --with pytest pytest \
  assignments/games102/tests/test_games102.py::test_hw8_lloyd_cvt_stays_in_domain_and_decreases_sampled_energy -q
```

The oracle checks domain containment and monotonic sampled-energy reduction.
Grid quadrature makes the run independent of a platform-specific Voronoi UI.
