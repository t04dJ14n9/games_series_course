cmake_minimum_required(VERSION 3.16)
project(GAMES101_HW6 LANGUAGES CXX)
option(GAMES101_HEADLESS "Build the deterministic headless harness" ON)

include(../cmake/Games101Artifact.cmake)
games101_artifact(Raytracing hw6)

if(NOT GAMES101_HEADLESS)
    add_executable(RaytracingOfficial main.cpp Renderer.cpp Scene.cpp BVH.cpp Vector.cpp)
    target_compile_features(RaytracingOfficial PRIVATE cxx_std_17)
    set_target_properties(RaytracingOfficial PROPERTIES RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bin")
    file(COPY "${CMAKE_CURRENT_SOURCE_DIR}/models" DESTINATION "${CMAKE_BINARY_DIR}")
    add_test(NAME hw6_official_bvh_raytracer COMMAND RaytracingOfficial)
    set_tests_properties(
        hw6_official_bvh_raytracer
        PROPERTIES WORKING_DIRECTORY "${CMAKE_BINARY_DIR}/models"
    )
endif()
