#ifndef VENDORED_H
#define VENDORED_H

#include <string.h>

int vendored_zero(int unused);

/* Upstream style with a clang-tidy finding: owned lint must not report vendored headers. */
static inline int vendored_same(const char *a, const char *b) {
    if (strcmp(a, b)) {
        return 0;
    }
    return 1;
}

#endif /* VENDORED_H */
