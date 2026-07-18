# HW0 — Vulkan triangle

## Algorithm

Create a Vulkan instance/device/swapchain, upload three colored vertices, build
a triangle-list graphics pipeline, and issue one three-vertex `vkCmdDraw` per
frame. The portable oracle rasterizes with pixel-center barycentric coordinates.

## Run

Build the `homework0` target and run it with the Vulkan loader. On macOS the
course-level gate performs the complete clean configure, MoltenVK selection,
bounded render, and framebuffer capture:

```sh
bash assignments/games106/verify_macos.sh
```

## Verification

The regression checks coverage, barycentric color interpolation, the real
Vulkan calls, deterministic teaching evidence, and GLSL compilation. The macOS
gate additionally reproduces the actual 1280×720 swapchain pixels twice and
rejects validation-layer errors.

## Limitations

The CPU image is a deterministic mathematical oracle and the captured MoltenVK
frame is original-lane evidence; neither predicts performance on a discrete
Vulkan GPU.
