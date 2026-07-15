# GAMES202 HW3 — screen-space ray-traced global illumination

## Algorithm

The renderer first fills world position, normal, diffuse, depth, and shadow
G-buffers. The final shader evaluates direct Lambertian light, draws
cosine-weighted hemisphere samples, marches each ray in screen space with
binary refinement at a depth crossing, and evaluates direct lighting at the
hit as a one-bounce indirect estimator divided by its sampling PDF.

## Run

```sh
cd assignments/games202/hw3/webgl
python3 -m http.server 8203
```

Open `http://127.0.0.1:8203/` and orbit inside the official cave scene.

## Verification

```sh
uv run --python 3.12 --with pytest --with numpy --with pillow \
  pytest -q assignments/games202/tests/test_games202.py -k hw3
```

The independent reference checks a known hit and miss, exact Lambertian direct
light, and convergence of the `f cos(theta) / pdf` diffuse estimator.

## Limitations

Screen-space rays cannot see geometry outside the viewport or behind the first
depth layer. Step size and thickness are scene-scale approximations; production
engines normally add hierarchical depth, temporal reuse, and disocclusion
handling.

