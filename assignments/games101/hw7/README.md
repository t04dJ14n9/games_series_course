# GAMES101 HW7 — seeded Monte Carlo path tracing

The official starter now contains direct emissive-area sampling, visibility
tests, BSDF sampling, PDF/cosine weighting, and Russian-roulette continuation,
along with the completed BVH and triangle routines inherited from HW6.
BVH leaves and multiple emitters are selected in proportion to surface area,
and the reported PDF is the corresponding global area density. Sphere points
use uniform-area sampling. The original renderer's single `mt19937` engine is
seeded explicitly, so its stochastic path is reproducible as well as the
portable probe.

The headless deliverable renders a true 512×512 image at 8 samples per pixel.
Its splitmix64 seed controls camera jitter, hemisphere samples, and roulette.
The probe also estimates diffuse-environment radiance and reports the variance
of 1024- and 4096-sample means.

```sh
cmake -S . -B ../../_verification/games101/build/hw7 -DGAMES101_HEADLESS=ON
cmake --build ../../_verification/games101/build/hw7
ctest --test-dir ../../_verification/games101/build/hw7 --output-on-failure
../../_verification/games101/build/hw7/bin/Raytracing --probe --seed 101 --samples 4096
```

Configure without headless mode to build the original Cornell-box renderer as
`RaytracingOfficial`. Resolution, samples, seed, and output are explicit:

```sh
RaytracingOfficial --seed 101 --width 784 --height 784 --spp 16 \
  --output cornell-seed101.ppm
```

Native CTests statistically check equal- and unequal-area selection, the
multi-emitter PDF, uniform sphere moments, and repeatable random sequences;
they also run a bounded seeded Cornell render. The portable probe remains the
lower-cost ≥512×512, ≥8-spp submission lane.
