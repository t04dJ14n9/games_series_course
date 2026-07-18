# GAMES301 portable assignments

The portable lane implements all four 2022 public assignments in NumPy and
keeps a narrow native formula smoke. The recovered Qt/PolyMesh viewer has no
retained redistribution license, so it remains in the private raw archive and
is not part of the public repository.

## Run the verified gate

```bash
PYTHONDONTWRITEBYTECODE=1 uv run --with pytest --with numpy --with pillow \
  pytest assignments/games301/tests -q
```

## Run the recovered official sample

`samples/cathead.obj` is a byte-identical extraction of `cathead.obj` from the
official `matlab_template.zip`. Run every assignment over it with:

```bash
rm -rf /tmp/games301-cathead
PYTHONPATH=assignments/games301/headless-oracles \
  uv run --with numpy python -m games301.sample_runner \
  --mesh assignments/games301/samples/cathead.obj \
  --output /tmp/games301-cathead
```

The expected deterministic record is
`sample-results/cathead-metrics.json`.

## Regenerate the synthetic teaching diagrams

```bash
rm -rf /tmp/games301-results
PYTHONPATH=assignments/games301/headless-oracles \
  uv run --with numpy --with pillow python -m games301.generate \
  --output /tmp/games301-results
```

The generator refuses non-empty output directories. The checked-in equivalent
is under `results/`.

## Native scope

The optional recovered Qt/OpenGL viewer can be materialized locally under
`original/framework/Surface_Framework_Cmake` by following
[`../SOURCE_MATERIALIZATION.md`](../SOURCE_MATERIALIZATION.md). It still needs
Qt 5, has no successful build on this host, and is not published here.
`original/` builds a deliberately narrow AppleClang/Eigen **formula smoke** for
Tutte/Floater, the SD element formula, and the Yamabe linear solve. It is not
presented as the original viewer or as a second implementation of every
assignment.
