add_library(vendored STATIC vendored.c)
target_include_directories(vendored PUBLIC include)
