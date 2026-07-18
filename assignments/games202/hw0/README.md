# GAMES202 HW0 — Blinn–Phong shading

## Algorithm

This assignment establishes the real-time rendering data path: OBJ vertices and
normals flow through WebGL, while the fragment shader combines Lambert diffuse
and Blinn–Phong specular lobes. Directions are normalized, back-facing light is
rejected, point-light radiance uses inverse-square attenuation, and the result
is gamma encoded only after lighting in linear space.

## Run

From `assignments/games202/hw0/webgl`, serve the directory instead of opening
`index.html` directly:

```sh
python3 -m http.server 8200
```

Open `http://127.0.0.1:8200/`. The official Mary mesh, material, and texture are
loaded by the recovered framework.

## Verification

The fixed CPU oracle checks an exact front-facing case, ambient-only back-face
behavior, finiteness, and the completed original shader/material:

```sh
uv run --python 3.12 --with pytest --with numpy --with pillow \
  pytest -q assignments/games202/tests/test_games202.py -k hw0
```

## Limitations

The CPU oracle verifies the equation independently; it is not a replacement
for the browser/WebGL lane. Browser captures are host/GPU evidence and may vary
slightly in antialiasing and floating-point precision.

