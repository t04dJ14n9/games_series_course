# GAMES102 portable assignment suite

This directory contains original NumPy/SciPy implementations of all ten
public GAMES102 assignments.  The numerical core is deliberately separated
from UI code so it runs deterministically on Apple Silicon.  The recovered
Utopia/DirectX 12 project publishes targets for HW1 and HW3--HW7, whose native
Windows runs remain external.  HW2 instead recommends Python/TensorFlow while
permitting other frameworks, and HW8--HW10 publish algorithm prompts without
Utopia starter targets; their manifest lanes record that distinction.

## Reproduce

```bash
uv sync --project assignments/games102 --locked
uv run --project assignments/games102 --with pytest \
  pytest assignments/games102/tests -q
uv run --project assignments/games102 \
  python -m games102.artifacts --output assignments/games102/results
```

The package is split by algorithm rather than UI screen:

- `fitting.py`: HW1 polynomial/Gaussian/least-squares/ridge fitting and the
  HW2 one-hidden-layer RBF network;
- `curves.py`: HW3 parameterization, the HW4 editable cubic model, and HW5
  subdivision masks;
- `mesh.py`: HW6 local relaxation, HW7 sparse global solves/Tutte embedding,
  and HW9 topology-checked QEM;
- `cvt.py`: HW8 deterministic clipped Lloyd iteration;
- `reconstruction.py`: HW10 PCA normals, implicit RBF fitting, and marching
  cubes extraction.

`results/metrics.json` is the machine-readable run record.  Each homework
README explains its derivation, implementation landmark, and result artifact.
