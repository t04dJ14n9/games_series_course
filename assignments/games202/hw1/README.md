# GAMES202 HW1 — shadow mapping, PCF, and PCSS

## Algorithm

Pass one packs the light-space depth map. Pass two projects each receiver into
that map. A single comparison produces hard shadows; percentage-closer
filtering averages several comparisons; PCSS first searches for blockers, then
sets the filter radius from receiver–blocker separation so distant receivers
have wider penumbrae.

## Run

```sh
cd assignments/games202/hw1/webgl
python3 -m http.server 8201
```

Open `http://127.0.0.1:8201/`. The completed fragment shader selects PCSS by
default; `useShadowMap` and `PCF` remain available for comparison.

## Verification

```sh
uv run --python 3.12 --with pytest --with numpy --with pillow \
  pytest -q assignments/games202/tests/test_games202.py -k hw1
```

The synthetic step-depth map proves binary visibility, bounded PCF, and a PCSS
transition that grows when the receiver moves away from the blocker.

## Limitations

The starter exposes a fixed light radius and Poisson sample budget rather than
a calibrated physical area light. Shadow bias is scene-scale dependent and can
still require tuning for a different asset.

