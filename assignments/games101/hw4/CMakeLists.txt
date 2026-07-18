cmake_minimum_required(VERSION 3.16)
project(GAMES101_HW4 LANGUAGES CXX)
option(GAMES101_HEADLESS "Build the deterministic headless harness" ON)

include(../cmake/Games101Artifact.cmake)
games101_artifact(BezierCurve hw4)

if(NOT GAMES101_HEADLESS)
    find_package(OpenCV REQUIRED COMPONENTS core highgui imgcodecs imgproc)
    add_executable(BezierCurveOfficial main.cpp)
    target_compile_features(BezierCurveOfficial PRIVATE cxx_std_17)
    target_link_libraries(BezierCurveOfficial PRIVATE ${OpenCV_LIBS})
    target_include_directories(BezierCurveOfficial PRIVATE ${OpenCV_INCLUDE_DIRS})
    set_target_properties(BezierCurveOfficial PROPERTIES RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bin")
    add_test(
        NAME hw4_official_bezier_application
        COMMAND BezierCurveOfficial --headless "${CMAKE_BINARY_DIR}/hw4-official.png"
    )
endif()
