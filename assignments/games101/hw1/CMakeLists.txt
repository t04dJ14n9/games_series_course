cmake_minimum_required(VERSION 3.16)
project(GAMES101_HW1 LANGUAGES CXX)
option(GAMES101_HEADLESS "Build the deterministic headless harness" ON)

include(../cmake/Games101Artifact.cmake)
games101_artifact(Rasterizer hw1)

if(NOT GAMES101_HEADLESS)
    find_package(Eigen3 CONFIG REQUIRED)
    find_package(OpenCV REQUIRED COMPONENTS core highgui imgcodecs)
    add_executable(RasterizerOfficial main.cpp rasterizer.cpp Triangle.cpp)
    target_compile_features(RasterizerOfficial PRIVATE cxx_std_17)
    target_link_libraries(RasterizerOfficial PRIVATE Eigen3::Eigen ${OpenCV_LIBS})
    target_include_directories(RasterizerOfficial PRIVATE ${OpenCV_INCLUDE_DIRS})
    set_target_properties(RasterizerOfficial PROPERTIES RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bin")
    add_test(
        NAME hw1_official_rasterizer
        COMMAND RasterizerOfficial -r 30 "${CMAKE_BINARY_DIR}/hw1-official.png"
    )
endif()
