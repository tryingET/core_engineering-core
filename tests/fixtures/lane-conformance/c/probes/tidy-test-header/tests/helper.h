#ifndef HELPER_H
#define HELPER_H

#include <string.h>

static inline int helper_same(const char *a, const char *b) {
    if (strcmp(a, b)) {
        return 0;
    }
    return 1;
}

#endif /* HELPER_H */
