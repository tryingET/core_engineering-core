// expect: build-test binary
// A C23 / GNU construct, rejected under -std=c11 -Wpedantic -Werror. The wording differs:
// GCC 13 "binary constants are a C2X feature or GCC extension", GCC 14+ "... a C23 feature ...",
// Clang "binary integer literals are a C23 extension". "binary" is the construct, common to all.
int demo_five(void) { return 0b101; }
