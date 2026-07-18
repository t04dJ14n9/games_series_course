# GAMES104 PA01 — Piccolo build and editor tour

Source snapshot: `ffa910856f9f9869d1d02bde7f22362d8a50b312`.

## Algorithm

PA01 is an environment and engine-workflow exercise rather than a new algorithm.
It establishes the PiccoloEditor build, Vulkan renderer, serialized world assets,
and the boundary between Editor Mode and Game Mode.

## Run

Configure and build the `PilotEditor` target (the executable is the Piccolo
editor) with the CMake commands recorded in
`results/pa01/toolchain.json`. On macOS, export the MoltenVK ICD and Khronos
validation-layer paths first. Launch the editor from its generated runtime folder
so relative engine assets resolve.

In Editor Mode, select the robot, edit its transform, add and delete an entity,
then save and reload the level. Switch to Game Mode to drive the robot with the
documented movement, sprint, camera, and jump controls.

## Verification

`vulkaninfo --summary` reports Apple M3 Pro through MoltenVK with the validation
layer present. A full original pass additionally needs the `PilotEditor`
configure, build, launch, save/reload, and robot-control smoke.

## Limitations

The official 2022 snapshot's README limits macOS support to x86_64 and explicitly
says that M1 is unsupported. On this arm64 host, Rosetta can execute the bundled
x86_64 `meta_parser`, but Xcode 26.6's libc++ headers are incompatible with that
historical parser: reflected `std::vector<T>` fields are generated as `int`, and
`PilotRuntime` consequently fails to compile. The deterministic portable checks
and live MoltenVK probe pass, while the interactive original lane remains an
external x86_64/legacy-toolchain check rather than an inferred pass.
