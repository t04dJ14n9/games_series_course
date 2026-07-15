# GAMES202 HW5 — spatiotemporal denoising

## Algorithm

The spatial pass is a joint bilateral filter over screen distance, beauty
color, normal angle, and geometric plane distance. Reprojection maps a current
world position into its object’s previous transform and screen location, then
rejects object-ID, normal, and depth mismatches. Temporal accumulation clamps
history to a current neighborhood before exponential averaging. The portable
reference also implements the optional edge-aware À-Trous wavelet pass.

## Run

```sh
cmake -S assignments/games202/hw5/denoiser \
  -B /tmp/games202-hw5 -DCMAKE_BUILD_TYPE=Release
cmake --build /tmp/games202-hw5 --parallel
```

Place the official example frame sequence under `examples/box/input`, create
`examples/box/output`, then run:

```sh
cd assignments/games202/hw5/denoiser
/tmp/games202-hw5/Denoise examples/box/input examples/box/output 20
```

## Verification

```sh
uv run --python 3.12 --with pytest --with numpy --with pillow \
  pytest -q assignments/games202/tests/test_games202.py -k hw5
```

The oracle measures noise reduction and edge contrast, validates object-aware
motion reprojection and invalid-history reset, and proves À-Trous error
reduction.

## Limitations

The official EXR/matrix example dataset is password-gated and is not fabricated
or redistributed here. The C++ build can be verified locally without it, but an
end-to-end original sequence is `not_run` until that legitimate dataset is
provided.
