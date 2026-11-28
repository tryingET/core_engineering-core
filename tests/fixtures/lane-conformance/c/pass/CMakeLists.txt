cmake_minimum_required(VERSION 3.25)
project(demo LANGUAGES C)

find_package(Threads REQUIRED)

# Warnings belong to owned targets only; vendored code keeps its own flags.
option(OWNED_WARNINGS_AS_ERRORS "Treat warnings in owned targets as errors" OFF)
add_library(owned_warnings INTERFACE)
target_compile_options(owned_warnings INTERFACE -Wall -Wextra -Wpedantic
  $<$<BOOL:${OWNED_WARNINGS_AS_ERRORS}>:-Werror>)

# A vendored dependency with an unused parameter: it must not break the owned build.
add_subdirectory(third_party EXCLUDE_FROM_ALL)

file(GLOB demo_sources CONFIGURE_DEPENDS src/*.c)
add_library(demo ${demo_sources})
target_include_directories(demo PUBLIC include)
target_link_libraries(demo PUBLIC Threads::Threads vendored PRIVATE owned_warnings)

enable_testing()
file(GLOB demo_tests CONFIGURE_DEPENDS tests/*_test.c)
foreach(test_source IN LISTS demo_tests)
  get_filename_component(test_name ${test_source} NAME_WE)
  add_executable(${test_name} ${test_source})
  target_link_libraries(${test_name} PRIVATE demo owned_warnings)
  add_test(NAME ${test_name} COMMAND ${test_name})
endforeach()
