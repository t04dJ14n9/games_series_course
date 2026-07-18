cmake_minimum_required(VERSION 3.16)
project(GAMES101_HW3 LANGUAGES CXX)
option(GAMES101_HEADLESS "Build the deterministic headless harness" ON)

include(../cmake/Games101Artifact.cmake)
games101_artifact(ShaderLab hw3)

if(NOT GAMES101_HEADLESS)
    find_package(Eigen3 CONFIG REQUIRED)
    find_package(OpenCV REQUIRED COMPONENTS core highgui imgcodecs imgproc)
    add_executable(ShaderLabOfficial main.cpp rasterizer.cpp Triangle.cpp Texture.cpp)
    target_compile_features(ShaderLabOfficial PRIVATE cxx_std_17)
    target_link_libraries(ShaderLabOfficial PRIVATE Eigen3::Eigen ${OpenCV_LIBS})
    target_include_directories(ShaderLabOfficial PRIVATE ${OpenCV_INCLUDE_DIRS})
    set_target_properties(ShaderLabOfficial PROPERTIES RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bin")

    add_executable(
        HW3PerspectiveInterpolationTest
        native_tests/perspective_interpolation_test.cpp
        rasterizer.cpp
        Triangle.cpp
        Texture.cpp
    )
    target_compile_features(HW3PerspectiveInterpolationTest PRIVATE cxx_std_17)
    target_link_libraries(HW3PerspectiveInterpolationTest PRIVATE Eigen3::Eigen ${OpenCV_LIBS})
    target_include_directories(HW3PerspectiveInterpolationTest PRIVATE ${OpenCV_INCLUDE_DIRS} ${CMAKE_CURRENT_SOURCE_DIR})
    add_test(NAME hw3_official_perspective_interpolation COMMAND HW3PerspectiveInterpolationTest)
    add_test(
        NAME hw3_official_shader_application
        COMMAND ShaderLabOfficial "${CMAKE_BINARY_DIR}/hw3-official.png" phong
    )
    set_tests_properties(
        hw3_official_shader_application
        PROPERTIES WORKING_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}/models"
    )
endif()
