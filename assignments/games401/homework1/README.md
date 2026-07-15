# GAMES401 Homework 1 — CUDA duplicate removal

## Algorithm

The input is sorted with Thrust. `K_CountNumber` writes one at the start of each
equal-value run and zero elsewhere. Reduction gives the unique count; an
in-place exclusive scan converts flags into output indices; `K_RemoveDuplicates`
re-tests run heads and scatters each unique value to `output[radix[tId]]`.

The portable NumPy implementation uses the same four stages and tests empty,
singleton, all-equal, already sorted, reverse sorted, uint32-extreme, CUDA block
boundary, and one-million-element cases.

## Run

On an NVIDIA Linux/Windows CUDA host, run `../verify_nvidia.sh`. It creates an
isolated disposable source/build tree, verifies the official PeriDyno origin and
exact pinned homework revision before applying this source overlay, configures
CMake, builds the `Homework` test, and runs it through CTest.

## Verification

On any platform, run:

```sh
uv run --with pytest --with numpy --with pillow pytest assignments/games401/tests/test_games401.py -q
```

The portable test independently checks flags, exclusive scan, scatter, sorted
uniqueness, dtype, determinism, and completed CUDA integration.

## Limitations

CUDA cannot execute on Apple Silicon. The local tests are a portable semantic
oracle, not an original NVIDIA pass; the original lane remains external until
`verify_nvidia.sh` succeeds on compatible hardware.
