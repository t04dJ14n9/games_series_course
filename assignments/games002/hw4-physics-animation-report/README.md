# GAMES002 HW4: Physics Animation and Report

This project simulates a rigid sphere under constant gravity with event-resolved
floor impacts. One deterministic state sequence drives a portable PNG/MP4 lane
and a legacy VTK/PVD lane suitable for ParaView.

## Portable build

Build requirements are Python 3 (standard library only), FFmpeg, and Tectonic.
The verification suite additionally requires `ffprobe` and `pdfinfo` so video
frame count and PDF structure are checked authoritatively. From this directory
run:

```sh
bash ./build.sh
```

The build is idempotent. `simulate.py` accepts only this project's canonical
`results/` path; arbitrary, project-root, filesystem-root, and symlink output
paths are rejected. Within `results/`, it replaces only the known generated
children (`frames/`, `vtk/`, `sequence.pvd`, `metrics.json`, `metrics.tex`, and
`physics-animation.mp4`) and preserves unrelated entries. Generated-child
symlinks are unlinked without traversing their targets. The build also replaces
the fixed `.latex-build/` temporary directory and `report.pdf`. It fixes the
locale, time zone, source epoch, video metadata, encoder thread count,
simulation step, and frame count.

Generated artifacts are:

- `results/frames/frame-000.png` through `frame-071.png` at 640x360;
- matching legacy `results/vtk/frame-000.vtk` through `frame-071.vtk`;
- `results/sequence.pvd`, the ParaView time-series collection;
- `results/metrics.json`, including finite energy and penetration diagnostics;
- `results/physics-animation.mp4`, encoded at 24 frames per second; and
- `report.pdf`, compiled from the cited `report.tex` source.

Useful portable inspections are:

```sh
ffprobe -v error -select_streams v:0 \
  -show_entries stream=codec_name,nb_frames,width,height \
  -of json results/physics-animation.mp4
pdfinfo report.pdf
python3 -m json.tool results/metrics.json
```

The repository's canonical aggregate hash is SHA-256 over concatenated file
records of the form
`F\0<root-relative-POSIX-path-UTF-8>\0<lowercase-file-SHA-256>\n`. Records are
sorted by the UTF-8 bytes of their paths. Permissions, standalone directory
records, and timestamps are excluded; symlinks and paths outside `--root` are
rejected.

To check deterministic regeneration of the complete results tree and PDF, run:

```sh
python3 ../artifact_hash.py --root . results report.pdf
bash ./build.sh
python3 ../artifact_hash.py --root . results report.pdf
```

## ParaView original-toolchain lane

Exact command, run from this directory after the portable build:

```sh
paraview --data="$PWD/results/sequence.pvd"
```

Original-toolchain status on 2026-07-15: **NOT RUN - ParaView is not installed
in the verification environment (`command -v paraview` returned no path), and
no ParaView installation was attempted.** The PVD and all referenced legacy VTK
files are still generated for that later smoke test.

In ParaView, press Play to traverse the time steps. Coloring by `speed` or using
the `velocity` vector field exposes the exported point data.
