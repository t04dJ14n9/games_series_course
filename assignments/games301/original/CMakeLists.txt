cmake_minimum_required(VERSION 3.20)
project(Games301Assignments LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

find_package(Eigen3 REQUIRED NO_MODULE)

add_executable(games301_formula_smoke src/Games301Assignments.cpp)
target_link_libraries(games301_formula_smoke PRIVATE Eigen3::Eigen)

enable_testing()
add_test(NAME games301_formula_smoke COMMAND games301_formula_smoke --smoke)

# The untouched Qt/PolyMesh course framework is retained under framework/ for
# GUI integration on a compatible Qt/OpenGL setup. This supplemental target
# checks only selected Eigen formulas and makes no all-four-algorithm claim.
