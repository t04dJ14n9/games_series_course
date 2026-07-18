cmake_minimum_required(VERSION 3.16)
project(GAMES101_HW8 LANGUAGES C CXX)
option(GAMES101_HEADLESS "Build the deterministic headless harness" ON)

include(../cmake/Games101Artifact.cmake)
games101_artifact(RopeSim hw8)

if(NOT GAMES101_HEADLESS)
    find_package(OpenGL REQUIRED)
    find_package(Freetype REQUIRED)
    find_package(GLEW REQUIRED)
    find_package(glfw3 3.3 REQUIRED CONFIG)
    add_library(
        GAMES101CGL STATIC
        CGL/src/vector2D.cpp
        CGL/src/vector3D.cpp
        CGL/src/vector4D.cpp
        CGL/src/matrix3x3.cpp
        CGL/src/matrix4x4.cpp
        CGL/src/quaternion.cpp
        CGL/src/complex.cpp
        CGL/src/color.cpp
        CGL/src/osdtext.cpp
        CGL/src/osdfont.c
        CGL/src/viewer.cpp
        CGL/src/base64.cpp
        CGL/src/tinyxml2.cpp
    )
    target_include_directories(GAMES101CGL PUBLIC CGL/include PRIVATE CGL/src)
    target_link_libraries(GAMES101CGL PUBLIC OpenGL::GL Freetype::Freetype GLEW::GLEW glfw)
    target_compile_features(GAMES101CGL PUBLIC cxx_std_17)

    add_executable(RopeSimOfficial src/main.cpp src/application.cpp src/rope.cpp)
    target_include_directories(RopeSimOfficial PRIVATE CGL/include src)
    target_link_libraries(RopeSimOfficial PRIVATE GAMES101CGL)
    target_compile_features(RopeSimOfficial PRIVATE cxx_std_17)
    set_target_properties(RopeSimOfficial PROPERTIES RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bin")

    add_executable(
        HW8AssignmentTest
        native_tests/hw8_assignment_test.cpp
        src/application.cpp
        src/rope.cpp
    )
    target_include_directories(HW8AssignmentTest PRIVATE CGL/include src)
    target_link_libraries(HW8AssignmentTest PRIVATE GAMES101CGL)
    target_compile_features(HW8AssignmentTest PRIVATE cxx_std_17)
    target_compile_definitions(
        HW8AssignmentTest
        PRIVATE
        HW8_APPLICATION_SOURCE="${CMAKE_CURRENT_SOURCE_DIR}/src/application.cpp"
        HW8_ROPE_SOURCE="${CMAKE_CURRENT_SOURCE_DIR}/src/rope.cpp"
    )
    set_target_properties(HW8AssignmentTest PROPERTIES RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bin")
    add_test(NAME hw8_official_assignment_contract COMMAND HW8AssignmentTest)

    add_test(
        NAME hw8_official_viewer_smoke
        COMMAND RopeSimOfficial --smoke-frames 3 --screenshot "${CMAKE_BINARY_DIR}/viewer-smoke.ppm"
    )
endif()
