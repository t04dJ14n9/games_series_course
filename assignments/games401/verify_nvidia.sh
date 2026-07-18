#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPOSITORY="https://github.com/PeriDyno/peridyno.git"
COMMIT="8126fe2ee7f44f40acb5378abddae0298ff287ec"

command -v nvcc >/dev/null || { echo "NVIDIA CUDA nvcc is required" >&2; exit 2; }
command -v cmake >/dev/null || { echo "cmake is required" >&2; exit 2; }
command -v git >/dev/null || { echo "git is required" >&2; exit 2; }
command -v mktemp >/dev/null || { echo "mktemp is required" >&2; exit 2; }
command -v find >/dev/null || { echo "find is required" >&2; exit 2; }

RUN_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/games401-nvidia.XXXXXX")"
WORKTREE="${RUN_ROOT}/peridyno"
BUILD="${RUN_ROOT}/build"

cleanup()
{
  case "${RUN_ROOT##*/}" in
    games401-nvidia.*) rm -rf -- "${RUN_ROOT}" ;;
    *) echo "refusing to remove unexpected temporary path: ${RUN_ROOT}" >&2 ;;
  esac
}
trap cleanup EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM

git clone --no-checkout "${REPOSITORY}" "${WORKTREE}"
ACTUAL_ORIGIN="$(git -C "${WORKTREE}" remote get-url origin)"
[[ "${ACTUAL_ORIGIN}" == "${REPOSITORY}" ]] || {
  echo "unexpected PeriDyno origin: ${ACTUAL_ORIGIN}" >&2
  exit 3
}
git -C "${WORKTREE}" checkout --detach "${COMMIT}"
ACTUAL_HEAD="$(git -C "${WORKTREE}" rev-parse HEAD)"
[[ "${ACTUAL_HEAD}" == "${COMMIT}" ]] || {
  echo "unexpected PeriDyno commit: ${ACTUAL_HEAD}" >&2
  exit 3
}
git -C "${WORKTREE}" submodule update --init --recursive

SUPERPROJECT_STATUS="$(git -C "${WORKTREE}" status --porcelain=v1 --untracked-files=all)"
[[ -z "${SUPERPROJECT_STATUS}" ]] || {
  echo "fresh PeriDyno checkout is unexpectedly dirty" >&2
  exit 3
}
SUBMODULE_STATUS="$(git -C "${WORKTREE}" submodule status --recursive)"
if grep -Eq '^[+-U]' <<<"${SUBMODULE_STATUS}"; then
  echo "PeriDyno submodule provenance mismatch" >&2
  exit 3
fi

cp "${ROOT}/homework1/peridyno/tests/Cuda/Homework/RemoveDuplicates.cu" \
  "${WORKTREE}/tests/Cuda/Homework/RemoveDuplicates.cu"
mkdir -p "${WORKTREE}/examples/Cuda/Peridynamics/GAMES401_Final"
cp "${ROOT}/final-simulation/peridyno/main.cpp" \
  "${WORKTREE}/examples/Cuda/Peridynamics/GAMES401_Final/main.cpp"
cp "${ROOT}/final-simulation/peridyno/CMakeLists.txt" \
  "${WORKTREE}/examples/Cuda/Peridynamics/GAMES401_Final/CMakeLists.txt"

cmake -S "${WORKTREE}" -B "${BUILD}" \
  -DPERIDYNO_GPU_BACKEND=CUDA \
  -DPERIDYNO_TESTS=ON \
  -DPERIDYNO_EXAMPLE=ON \
  -DCMAKE_BUILD_TYPE=Release
cmake --build "${BUILD}" --parallel --config Release --target Homework GAMES401_Final
ctest --test-dir "${BUILD}" --output-on-failure -C Release -R '^Homework$'

HOMEWORK_EXE="$(find "${BUILD}" -type f \( -name 'Homework' -o -name 'Homework.exe' \) -print -quit)"
FINAL_EXE="$(find "${BUILD}" -type f \( -name 'GAMES401_Final' -o -name 'GAMES401_Final.exe' \) -print -quit)"
[[ -n "${HOMEWORK_EXE}" && -n "${FINAL_EXE}" ]]
"${HOMEWORK_EXE}" --gtest_filter=RemoveDuplicates.GPU
"${FINAL_EXE}" --smoke
echo "RemoveDuplicates and final-simulation NVIDIA checks passed"
