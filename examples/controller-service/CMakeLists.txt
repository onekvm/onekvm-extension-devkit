cmake_minimum_required(VERSION 3.16)
project(onekvm_example_controller_service LANGUAGES CXX)

set(ONEKVM_EXTENSION_VERSION "0.0.0-dev" CACHE STRING
  "OneKVM extension version written to manifest.json")
set(ONEKVM_EXTENSION_ARCH "unknown" CACHE STRING
  "OneKVM target architecture written to manifest.json")

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

find_package(PkgConfig REQUIRED)
pkg_check_modules(JSON_C REQUIRED IMPORTED_TARGET json-c)

add_executable(onekvm-example-controller-service src/main.cpp)
target_compile_options(onekvm-example-controller-service PRIVATE
  -Wall -Wextra -Wpedantic)
target_link_libraries(onekvm-example-controller-service PRIVATE
  PkgConfig::JSON_C)

set(VERSION "${ONEKVM_EXTENSION_VERSION}")
set(ARCH "${ONEKVM_EXTENSION_ARCH}")
configure_file(manifest.json.in manifest.json @ONLY)

install(TARGETS onekvm-example-controller-service RUNTIME DESTINATION bin)
install(FILES web/page.js DESTINATION web)
install(FILES "${CMAKE_CURRENT_BINARY_DIR}/manifest.json" DESTINATION .)

include(CTest)
if(BUILD_TESTING)
  add_test(NAME controller-protocol
    COMMAND ${CMAKE_CURRENT_SOURCE_DIR}/tests/controller-test.sh
            $<TARGET_FILE:onekvm-example-controller-service>)
endif()
