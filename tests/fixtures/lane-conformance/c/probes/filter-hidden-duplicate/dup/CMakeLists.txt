add_executable(dup_demo_test ../tests/demo_test.c)
target_link_libraries(dup_demo_test PRIVATE demo)
add_test(NAME demo_test COMMAND dup_demo_test)
