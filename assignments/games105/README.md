# GAMES105 assignment solutions

This directory is a solution copy of the public GAMES105 framework pinned at
commit `442b13ad9c50544889236d6541358c9c752f8458`. The immutable acquisition is
under `raw/games-courses/assets/games105/repositories/GAMES-105/`; `lab1`,
`lab2`, `labs`, and `lab3` are the editable integration copies. `LICENSE`
retains the upstream BSD 3-Clause notice for the publishable copy.

## Reproduce on Apple Silicon

The lockfile pins the tested arm64 environment: Python 3.12, NumPy 2.5.1,
SciPy 1.18.0, and Panda3D 1.10.16.

```sh
uv sync --project assignments/games105
uv run --project assignments/games105 pytest assignments/games105/tests -q
```

The fixed course acceptance gate remains:

```sh
uv run --with pytest --with numpy --with scipy \
  pytest assignments/games105/tests/test_games105.py -q
```

Run a genuine official-viewer smoke in a bounded offscreen buffer:

```sh
uv run --project assignments/games105 python \
  assignments/games105/tools/run_original_smokes.py \
  --lab labs --window offscreen --frames 12 \
  --output-dir assignments/games105/original-smoke
```

Change `--lab` to `lab1`, `lab2`, or `lab3`; use `--window onscreen` for the
auto-closing Cocoa-window lane. Lab 3's manifest command uses 600 offscreen
frames to execute 19,200 ODE substeps. Its runner records minimum root height,
maximum tilt, and maximum displacement, and exits nonzero if the character
falls. The checked evidence contains numerical JSON and captured PNGs.

## Conventions worth keeping straight

- Positions/rotations are local; translations/orientations are global.
- SciPy quaternions are `(x, y, z, w)`.
- Uppercase `XYZ` is the BVH intrinsic Euler sequence used by this course.
- Root trajectory alignment must rotate both root orientation and horizontal
  root translation.
- Skinning rotates each rest vertex about its rest joint before translating it
  to the current global joint.
- Static balance returns joint torques only; it does not smuggle in a root
  force. The floating-root exercise is a separate controller.

`tools/generate_results.py` produces five deterministic JSON artifacts and
refuses to touch a non-empty destination. Each lab README documents derivation,
integration landmarks, and common mistakes.

The official 155 MB `labs/material/test.bam` runtime asset is intentionally
ignored for normal Git publication. Reacquire and verify it using
`labs/material/ASSET-PROVENANCE.md` before running the original skinning lane.
