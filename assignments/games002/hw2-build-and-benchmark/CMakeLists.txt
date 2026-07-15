cmake_minimum_required(VERSION 3.20)
project(games002_sort_benchmark LANGUAGES CXX)

add_executable(main hello/main.cpp)
add_executable(sort_benchmark main.cpp)
target_compile_features(main PRIVATE cxx_std_17)
target_compile_features(sort_benchmark PRIVATE cxx_std_17)
if(MSVC)
  target_compile_options(main PRIVATE /W4 /permissive-)
  target_compile_options(sort_benchmark PRIVATE /W4 /permissive-)
else()
  target_compile_options(main PRIVATE -Wall -Wextra -Wpedantic)
  target_compile_options(sort_benchmark PRIVATE -Wall -Wextra -Wpedantic)
endif()

include(CTest)
if(BUILD_TESTING)
  add_test(NAME hello_world COMMAND main)
  set_tests_properties(hello_world PROPERTIES
    PASS_REGULAR_EXPRESSION "Hello, World!")
  add_test(NAME deterministic_sort_equivalence
    COMMAND sort_benchmark --size 20000 --seed 20240715 --json)
endif()
