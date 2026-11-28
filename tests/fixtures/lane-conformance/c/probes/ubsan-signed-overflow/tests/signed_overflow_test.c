#include <limits.h>

int main(void) {
    volatile int n = INT_MAX;
    volatile int result = n + 1;
    (void)result;
    return 0;
}
