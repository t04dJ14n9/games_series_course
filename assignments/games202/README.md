# GAMES202: real-time rendering, understood as a backend engineer

GAMES202 is a compact tour of the state and data dependencies inside a modern
renderer. This directory preserves the official WebGL/C++ frameworks, completes
their algorithms, and adds deterministic CPU oracles so every concept can be
studied on Apple Silicon without pretending that a screenshot proves the math.

```mermaid
flowchart LR
  A["HW0: material + lights"] --> B["HW1: visibility cache"]
  B --> C["HW2: offline transport cache"]
  B --> D["HW3: frame-local G-buffers"]
  A --> E["HW4: energy contract"]
  C --> F["HW5: temporal state + validation"]
  D --> F
  E --> F
```

## What each assignment is really teaching

| Assignment | Rendering concept | Useful backend analogy | Verified lane |
| --- | --- | --- | --- |
| HW0 | Coordinate spaces and Blinn–Phong shading | A request only makes sense after every field uses the same schema/units | CPU equation + original WebGL frame |
| HW1 | Shadow maps, PCF, PCSS | Materialized view plus a probabilistic/filtered lookup | CPU visibility tests + original two-pass WebGL frame |
| HW2 | Spherical harmonics and PRT | Expensive offline job produces a compact read-optimized cache | CPU SH oracle + deterministic native Nori + WebGL viewer |
| HW3 | G-buffers and screen-space ray marching | A frame graph is a DAG of typed intermediate tables | CPU hit/estimator oracle + original WebGL frame |
| HW4 | GGX and Kulla–Conty compensation | Preserve a system-wide invariant (energy) despite a lossy local model | White-furnace oracle + native LUT tools + WebGL comparison |
| HW5 | Spatial/temporal denoising and reprojection | Stateful stream processing with identity, history validation, and reset rules | CPU quality metrics + native synthetic CTest |

The most important mental shift is that a renderer is not “one shader.” It is a
pipeline of contracts: coordinate spaces, resource lifetime, synchronization,
sampling distributions, history validity, and numerical bounds. Those are close
to the concerns of a distributed backend; the latency budget is simply one
frame and most state lives on the GPU.

## Recommended reading order

1. Run the portable suite and open `results/hw0.png` through `results/hw5.png`.
2. Read each `hwN/README.md`, then the corresponding oracle under
   `headless-oracles/games202/`.
3. Compare the oracle with the real shader/C++ implementation. Trace inputs,
   spaces, PDFs, and rejection conditions rather than reading files linearly.
4. Inspect `browser-evidence/` for HW0–HW4. For HW2, also inspect
   `hw2/original-smoke/prt-shadowed-indoor.png`.
5. Re-run the native lanes only after the invariant is clear; otherwise the
   framework noise hides the lesson.

## Run the deterministic acceptance suite

```sh
uv run --python 3.12 --with pytest --with numpy --with pillow \
  pytest -q assignments/games202/tests
```

Regenerate the six teaching images twice and compare the trees:

```sh
PYTHONPATH=assignments/games202/headless-oracles \
  uv run --python 3.12 --with numpy --with pillow \
  python -m games202.generate \
  --output /tmp/games202-results
```

## Platform boundary

WebGL runs through the browser's Metal-backed graphics stack on macOS. The
native HW2 and HW4 tools build with AppleClang; HW5's original C++ algorithm
passes a synthetic CTest. The official HW5 EXR/matrix sequence is password-
gated, so its end-to-end dataset lane remains `not_run` rather than being
fabricated. This is the same policy used throughout the course archive: verify
portable semantics locally, run genuine original frameworks where supported,
and name external hardware/data gates explicitly.
