// expect: tidy relative #include hides
// expect: justfile-ci relative #include hides
#include "../third_party/include/vendored.h"

int demo_vendored_same(const char *a, const char *b) { return vendored_same(a, b); }
