# HW4 — compressed cubemap

## Algorithm

Encode every 4×4 texel tile as a native 128-bit ASTC LDR block, preserve all six
cubemap faces and mip levels in KTX, request the ASTC device feature, and upload
with `VK_FORMAT_ASTC_4x4_UNORM_BLOCK` for direct sampling.

## Run

From the repository root, regenerate the checked cubemap into a temporary file
with the complete, dependency-pinned command:

```sh
uv run --python 3.12 --with numpy python \
  assignments/games106/tools/encode_cubemap_astc.py \
  --input assignments/games106/vulkan/data/textures/cubemap_yokohama_rgba.ktx \
  --output /tmp/cubemap_yokohama_astc4x4.ktx
cmp /tmp/cubemap_yokohama_astc4x4.ktx \
  assignments/games106/vulkan/data/homework/textures/hw4/cubemap_yokohama_astc4x4.ktx
```

The encoder refuses to overwrite an existing output. Then build and launch
`homework4`; MoltenVK maps supported ASTC sampling to Metal.

## Verification

The portable lane decodes the physical blocks, checks KTX2 structure, compression
ratio and PSNR. The original lane loads the generated 10-mip, six-face cubemap
under Vulkan validation.

Two different quality measurements are reported and must not be conflated:

- The small, smooth **synthetic** 128×96 teaching image is 38.306207 dB RGB
  PSNR at an exact 25% ASTC block-payload ratio.
- The actual six-face, ten-mip **Yokohama** cubemap is 25.223660 dB aggregate
  RGB PSNR. Its compressed KTX is 2,097,448 bytes versus 8,388,736 bytes for
  the RGBA KTX, or 25.0031% as a whole-file ratio (the block payload remains
  exactly 25%). Its SHA-256 is
  `8c23de1d1e62a4b1a5678a4153c52f50d3fd0bf5fa0da6efd7571f72e2fb7747`.

## Limitations

The compact teaching encoder emits standards-compliant constant-color ASTC
blocks; production encoders search more ASTC modes and achieve better quality at
the same fixed 8 bits per 4×4 block.
