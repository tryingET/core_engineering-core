// expect: build-test C23
// A C23 / GNU construct: GCC says "binary constants are a C23 feature", Clang "... are a C23 extension".
int demo_five(void) { return 0b101; }
