# HW2 — content/motion adaptive VRS

## Algorithm

The shading-rate image starts entirely at 1×1, so the first frame never relies
on guessed screen-space content. Each recorded frame then copies its actual
swapchain color and depth attachments to host-visible buffers after the render
pass and before presentation. Once that frame has completed, the next rate map
is computed from:

- the maximum four-neighbor luminance gradient in each hardware shading tile;
- the maximum camera-motion speed in that tile, reconstructed from depth with
  the current and preceding view-projection matrices.

High detail or fast motion selects 1×1, moderate activity selects 2×2, and
smooth static regions select 4×4. Refinement happens immediately; coarsening is
limited to one rung per completed frame, which suppresses flicker without
overriding a conservative high-detail result. The host-generated map is then
uploaded with explicit `SHADING_RATE_OPTIMAL_NV → TRANSFER_DST_OPTIMAL →
SHADING_RATE_OPTIMAL_NV` transitions before the following frame uses it.

## Run

The portable map runs on macOS with the course test command. The original path
must run externally on NVIDIA Vulkan hardware exposing
`VK_NV_shading_rate_image`; launch the `homework2` binary with the NVIDIA ICD.
AppleClang can compile the preserved framework and HW2 source on macOS, but
MoltenVK cannot execute this NVIDIA extension.

## Verification

The deterministic portable regression checks repeatability, conservative
high-frequency and fast-motion selection, coarse static tiles, and hysteresis.
Focused original-lane tests reject the former radial/vertical coordinate
pattern and require full-rate bootstrap, in-command-buffer color/depth copy,
depth reconstruction, per-tile maxima, recurring upload, and both rate-image
layout transitions. The original C++ target is compile-checked on AppleClang;
runtime validation remains an NVIDIA-machine step.

## Limitations

MoltenVK does not expose `VK_NV_shading_rate_image`, so original GPU verification
is `external_platform_required`. This teaching implementation uses synchronous
CPU readback because the preserved framework already serializes frames with a
queue wait. A production renderer should generate the rate image in compute and
consume a motion-vector attachment asynchronously. The supplied Sponza scene is
static, so the reconstructed motion represents camera motion; independently
animated-object motion would require that explicit motion attachment.
