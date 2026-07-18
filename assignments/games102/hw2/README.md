# HW2 — RBF neural-network regression

[Official prompt (pinned upstream)](https://github.com/Ubpa/GAMES102/blob/d26146cba6bdff436c0e8ae9b1848d188d3c3cb8/homeworks/hw2/README.md)

The hidden layer contains fixed Gaussian features
`phi_i(x)=exp(-(x-c_i)^2/(2 width^2))`.  Centers are sampled uniformly across
the training interval, and an affine skip connection plus the hidden weights
is solved by regularized least squares.  This is the closed-form training rule
for a single-hidden-layer RBF network; it avoids optimizer randomness while
retaining the network described by the prompt.

Implementation: `src/games102/fitting.py` (`RBFNetwork`).  The fixed-seed
result is [hw2_rbf_network.png](../results/hw2_rbf_network.png).

```bash
uv run --project assignments/games102 --with pytest pytest \
  assignments/games102/tests/test_games102.py::test_hw2_rbf_network_fits_a_smooth_function -q
```

The oracle requires mean squared training error below `2e-4`; the recorded
value is in `results/metrics.json`.  The prompt recommends TensorFlow but
explicitly permits other languages and frameworks, and the recovered source
tree contains no Utopia target for HW2.
