cmake_minimum_required(VERSION 3.16)
project(GAMES101_HW7 LANGUAGES CXX)
option(GAMES101_HEADLESS "Build the deterministic headless harness" ON)

include(../cmake/Games101Artifact.cmake)
games101_artifact(Raytracing hw7)

if(NOT GAMES101_HEADLESS)
    add_executable(RaytracingOfficial main.cpp Renderer.cpp Scene.cpp BVH.cpp Vector.cpp)
    target_compile_features(RaytracingOfficial PRIVATE cxx_std_17)
    if(MSVC)
        target_compile_options(RaytracingOfficial PRIVATE /we4715)
    else()
        target_compile_options(RaytracingOfficial PRIVATE -Werror=return-type)
    endif()
    set_target_properties(RaytracingOfficial PROPERTIES RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bin")

    add_executable(
        HW7LightSamplingTest
        native_tests/light_sampling_test.cpp
        BVH.cpp
        Scene.cpp
        Vector.cpp
    )
    target_compile_features(HW7LightSamplingTest PRIVATE cxx_std_17)
    target_include_directories(HW7LightSamplingTest PRIVATE ${CMAKE_CURRENT_SOURCE_DIR})
    if(MSVC)
        target_compile_options(HW7LightSamplingTest PRIVATE /we4715)
    else()
        target_compile_options(HW7LightSamplingTest PRIVATE -Werror=return-type)
    endif()
    add_test(NAME hw7_official_light_sampling COMMAND HW7LightSamplingTest)

    add_executable(HW7RenderOptionsTest native_tests/render_options_test.cpp)
    target_compile_features(HW7RenderOptionsTest PRIVATE cxx_std_17)
    target_include_directories(HW7RenderOptionsTest PRIVATE ${CMAKE_CURRENT_SOURCE_DIR})
    add_test(NAME hw7_official_render_options COMMAND HW7RenderOptionsTest)

    file(COPY "${CMAKE_CURRENT_SOURCE_DIR}/models" DESTINATION "${CMAKE_BINARY_DIR}")
    add_test(
        NAME hw7_official_seeded_renderer
        COMMAND RaytracingOfficial --seed 2026 --width 32 --height 32 --spp 4
                --output "${CMAKE_BINARY_DIR}/hw7-official.ppm"
    )
    set_tests_properties(
        hw7_official_seeded_renderer
        PROPERTIES WORKING_DIRECTORY "${CMAKE_BINARY_DIR}/models"
    )
endif()
