# HW10 — implicit RBF surface reconstruction

[Official prompt (pinned upstream)](https://github.com/Ubpa/GAMES102/blob/d26146cba6bdff436c0e8ae9b1848d188d3c3cb8/homeworks/hw10/README.md)

This submission chooses the prompt's RBF option.  Local PCA over a k-nearest
neighborhood estimates each point normal, which is oriented away from the
cloud centroid.  Because surface samples alone only impose the trivial
condition `f(p)=0`, paired samples at `p +/- epsilon n` add signed constraints
`+/- epsilon`.  A degree-one thin-plate RBF interpolates the implicit field;
marching cubes extracts its zero set on a padded regular grid.

Implementation: `src/games102/reconstruction.py`.  Results:
[surface OBJ](../results/hw10_rbf_surface.obj) and
[surface visualization](../results/hw10_rbf_surface.png).

```bash
uv run --project assignments/games102 --with pytest pytest \
  assignments/games102/tests/test_games102.py::test_hw10_rbf_reconstruction_extracts_a_near_spherical_surface -q
```

The analytical cloud is a unit sphere.  Verification checks normalized
on-surface residual, mesh size, finite geometry, and median reconstructed
radius; exact metrics are recorded in `results/metrics.json`.
