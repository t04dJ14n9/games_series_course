# HW3 — Stanford bunny mesh simplification

`simplify.py` reads the official Stanford bunny archive directly and applies
uniform 3-D vertex clustering twice. In a public clone without the private raw
archive, it falls back to the checked high-detail OBJ so the portable gate stays
executable; strict provenance mode still authenticates the canonical archive
when it is materialized locally. Vertices in each occupied grid cell are
averaged, degenerate and duplicate triangles are removed, and the surviving
indices are compacted. Fixed 9³ and 26³ grids make both the geometry and the
software-rendered PNG previews deterministic.

Run and verify the two required face-count bands:

```bash
python3 simplify.py \
  --output results \
  --verify
```

Outputs are `bunny-low.obj` (100–1,000 faces), `bunny-high.obj`
(1,000–10,000 faces), matching PNG renders, and `metrics.json`. The script has
no third-party runtime dependencies and validates triangle arity, index bounds,
face bands, and render signatures before returning success.

From this directory, the complete deterministic result set can be summarized
with the shared canonical path-and-content hash tool:

```bash
python3 ../artifact_hash.py --root . results
```

The aggregate is SHA-256 over concatenated
`F\0<root-relative-POSIX-path-UTF-8>\0<lowercase-file-SHA-256>\n` records sorted
by path UTF-8 bytes. File permissions, standalone directory records, and
timestamps are excluded; symlinks and paths outside `--root` are rejected.
