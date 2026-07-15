# GAMES202 HW2 — precomputed radiance transfer

## Algorithm

The C++ precomputer projects six cubemap faces into nine real order-2 spherical
harmonic coefficients using exact cubemap texel solid angles. Per-vertex
transport projects the cosine lobe with optional ray-traced visibility.
Interreflection extends shadowed transfer with deterministic cosine-weighted
bounces. The WebGL viewer takes a Frobenius dot product between the 3×3 light
and transport coefficient matrices in its vertex shader.

## Run

The checked-in viewer includes official bunny transport/light records recovered
from the public course package:

```sh
cd assignments/games202/hw2/viewer
python3 -m http.server 8202
```

Open `http://127.0.0.1:8202/`. To regenerate records, configure and build
`assignments/games202/hw2/prt-precompute`, then run `nori --headless
scenes/prt.xml`. The convenience gate below performs those steps in a clean
temporary build directory.

## Verification

```sh
uv run --python 3.12 --with pytest --with numpy --with pillow \
  pytest -q assignments/games202/tests/test_games202.py -k hw2

bash assignments/games202/hw2/verify_original.sh
```

The oracle validates constant-environment projection, unshadowed/shadowed/one-
bounce transfer ordering, and a rotation identity over independent probe
directions. The original-framework gate clean-builds Nori with AppleClang,
precomputes the official Indoor scene twice, compares the light/transport
records and 768×768 render byte-for-byte, checks the stored reference render,
and validates the WebGL viewer capture.

## Limitations

Order two stores only low-frequency lighting. The recovered dependency tree
requires CMake's compatibility policy flag on current macOS, but its headless
C++ lane is verified successfully. The legacy interactive NanoGUI window is
not needed by this deterministic gate and is not claimed as separately tested.
