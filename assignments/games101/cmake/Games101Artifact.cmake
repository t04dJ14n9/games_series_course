enable_testing()

function(games101_artifact TARGET ARTIFACT_ID)
    set(CMAKE_CXX_STANDARD 17)
    set(CMAKE_CXX_STANDARD_REQUIRED ON)
    set(CMAKE_CXX_EXTENSIONS OFF)
    set(CMAKE_RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bin")

    add_executable(${TARGET} probe.cpp)
    target_include_directories(${TARGET} PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/../common")
    target_compile_definitions(
        ${TARGET}
        PRIVATE
        GAMES101_RESULT_DIR="${CMAKE_CURRENT_SOURCE_DIR}/../../_verification/games101/results/${ARTIFACT_ID}"
    )
    if(MSVC)
        target_compile_options(${TARGET} PRIVATE /W4)
    else()
        target_compile_options(${TARGET} PRIVATE -Wall -Wextra -Wpedantic)
    endif()

    add_test(NAME ${ARTIFACT_ID}_algorithm_self_test COMMAND ${TARGET} --self-test)
endfunction()
