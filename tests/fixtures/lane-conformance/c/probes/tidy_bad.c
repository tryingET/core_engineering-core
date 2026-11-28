// expect: tidy bugprone-suspicious-string-compare
// expect: justfile-ci bugprone-suspicious-string-compare
#include <string.h>

int demo_same(const char *a, const char *b) {
    if (strcmp(a, b)) {
        return 0;
    }
    return 1;
}
