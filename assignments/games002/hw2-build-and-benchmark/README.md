# HW2 — CMake and sorting benchmark

This selects the C/C++ alternatives in both required sections. CMake builds
`hello/main.cpp` as an executable named `main`, which prints `Hello, World!`.
It also builds a deterministic benchmark: Mersenne-Twister input is sorted by
an iterative merge sort and by `std::sort`, with both timing and exact-output
equivalence reported. The prompt-scale default is 100,000,000 integers; tests
use a smaller explicit size so CI remains fast and memory-bounded.

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel
./build/main
./build/sort_benchmark --size 100000000 --seed 20240715
ctest --test-dir build --output-on-failure
```
