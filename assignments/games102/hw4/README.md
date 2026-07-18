# HW4 — editable piecewise cubic spline

[Official prompt (pinned upstream)](https://github.com/Ubpa/GAMES102/blob/d26146cba6bdff436c0e8ae9b1848d188d3c3cb8/homeworks/hw4/README.md)

Each segment is stored in cubic Hermite form with its two positions and two
one-sided tangents.  A natural-cubic solve initializes equal first and second
derivatives at every interior knot (`C2`).  Tangent editing switches a join to
`G1` by making the two tangents parallel with independent magnitudes, or to
`G0` by allowing fully independent one-sided tangents while retaining the
shared position.  Point and join edits trigger one simultaneous constraint
solve, so every unedited C2 join remains C2 and restoring one join never
erases another join's state.

Implementation: `src/games102/curves.py` (`EditableSpline`).  The before/after
state is [hw4_editable_spline.png](../results/hw4_editable_spline.png).

```bash
uv run --project assignments/games102 --with pytest pytest \
  assignments/games102/tests/test_games102.py -q -k hw4
```

The headless data model exposes point moves, join modes, one-sided jets, and
sampling; a GUI only needs to translate pointer edits into those operations.
