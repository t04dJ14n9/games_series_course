cmake_minimum_required(VERSION 3.16)
project(GAMES101_Final_ServerVisualizer LANGUAGES CXX)
option(GAMES101_HEADLESS "Build the deterministic headless harness" ON)

include(../cmake/Games101Artifact.cmake)
games101_artifact(ServerVisualizer final)

if(NOT GAMES101_HEADLESS)
    add_test(NAME final_official_application COMMAND ServerVisualizer --probe)
endif()
