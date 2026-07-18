# GAMES202 HW4 — GGX and Kulla–Conty compensation

## Algorithm

The single-scattering term is the reciprocal GGX microfacet BRDF: GGX normal
distribution, separable Smith masking-shadowing, and Schlick Fresnel. The LUT
tools integrate directional albedo `E(mu)` and its cosine-weighted average by
both cosine-hemisphere Monte Carlo and deterministic Hammersley GGX importance
sampling. Kulla–Conty adds a separable multiple-scattering lobe for the energy
lost to masked microfacets, including the average-Fresnel series factor.

## Run

```sh
cmake -S assignments/games202/hw4/kulla-conty/lut-gen \
  -B /tmp/games202-hw4-lut -DCMAKE_BUILD_TYPE=Release
cmake --build /tmp/games202-hw4-lut --parallel
cd assignments/games202/hw4/kulla-conty
python3 -m http.server 8204
```

Run either matching pair in the same output directory:

- `lut-Emu-MC`, then `lut-Eavg-MC`, for the cosine-Monte-Carlo reference; or
- `lut-Emu-IS`, then `lut-Eavg-IS`, for the GGX-importance-sampled bonus.

Then open `http://127.0.0.1:8204/` for the WebGL viewer.

## Verification

```sh
uv run --python 3.12 --with pytest --with numpy --with pillow \
  pytest -q assignments/games202/tests -k hw4

bash assignments/games202/hw4/verify_original.sh
```

The Python gates check reciprocity, deterministic quadrature, bounded and
nonconstant directional/average albedo, agreement between estimators in the
stable region, and the white-furnace energy restored by compensation. The
original-framework gate performs a clean AppleClang build, reproduces all four
LUTs twice byte-for-byte, checks the known importance-sampled hashes, and
validates the captured WebGL comparison.

## Limitations

The LUT discretization is 128×128 and stores eight-bit PNG values in the
original framework. The bonus uses 1024 NDF half-vector samples rather than
visible-normal GGX sampling. A production renderer would normally prefer
floating-point textures and a sampling scheme tuned to its exact BRDF.
