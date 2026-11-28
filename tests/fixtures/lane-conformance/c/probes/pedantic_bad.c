// expect: build-test ISO C forbids
int demo_twice(int x) { return ({ int y = x; y + y; }); }
