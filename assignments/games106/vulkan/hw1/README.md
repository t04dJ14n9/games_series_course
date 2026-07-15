# HW1 — animated glTF PBR

## Algorithm

Load all Buster Drone glTF nodes, animation samplers and channels; interpolate
translations/scales linearly and rotations with quaternion slerp; rebuild world
transforms hierarchically. Tangents and normal maps form the TBN frame, while
base-color and metallic-roughness textures feed a Cook–Torrance BRDF. The
animated node model matrix participates in view-space position, inverse-
transpose normal, tangent, light-vector, and view-vector construction, so
lighting follows rigid node TRS animation and non-uniform scale correctly.

## Run

Build and run `homework1` with the repository `data` directory available. The
verified macOS lane is:

```sh
bash assignments/games106/verify_macos.sh
```

It clean-configures against the vendored headers and Homebrew Vulkan runtime,
then captures animation frames 2 and 60 through MoltenVK.

## Verification

Tests parse the real 51-node, 99-channel asset, sample start/middle/wrapped
poses, check unit quaternions, evaluate normal mapping/PBR, assert that node
transforms feed all lighting/TBN inputs, compile shaders, and run the original
framework with validation enabled. The two original framebuffer captures must
be nonconstant, deterministic across repeated runs, and different from each
other.

## Limitations

The supplied Buster asset contains rigid-node LINEAR TRS channels and no skin;
that fixed scope and the glTF metallic-roughness material path are covered.
General STEP/cubic-spline interpolation, skeletal skinning, and morph targets
are outside this assignment.
