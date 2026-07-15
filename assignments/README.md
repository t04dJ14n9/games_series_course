# GAMES assignment workspace

This directory holds original student implementations and concise verification
evidence. Official prompts, starter archives, and pinned upstream repositories
remain immutable under `raw/games-courses/`.

`manifest.json` is the authoritative inventory. It tracks 58 public artifacts
and separately records advertised assignments whose prompts are not publicly
available. Each public artifact has two verification lanes:

- `portable`: deterministic numerical, unit, property, render-metric, or CPU
  tests that can run on this Apple Silicon macOS host.
- `original`: the course's original framework or hardware path. Vulkan work is
  run through MoltenVK/Metal locally when supported; NVIDIA Vulkan and CUDA
  results require a compatible Windows/Linux host.

## Artifact states

- `source_missing`: an advertised public source has not been recovered.
- `ready`: the prompt/starter is archived and implementation may begin.
- `implemented`: the solution exists but verification is not fully green.
- `portable_verified`: deterministic portable checks pass.
- `original_verified`: portable and original-toolchain checks pass.
- `external_platform_required`: implementation is ready but a required hardware
  or operating-system validation cannot run on this Mac.
- `prompt_unavailable`: the course advertises work, but its authorized public
  prompt is unavailable; no assignment is invented.

Verification lane statuses are `not_run`, `passed`, `failed`, `blocked`, or
`external_platform_required`. A portable pass never changes an original lane.

Run the manifest gate with:

```bash
python3 tools/verify_games_assignments.py --root .
```
