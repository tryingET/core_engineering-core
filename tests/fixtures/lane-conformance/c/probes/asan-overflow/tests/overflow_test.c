#include <stdlib.h>

int main(void) {
    int *values = calloc(4, sizeof *values);
    volatile int index = 4;
    int result = values[index];
    free(values);
    return result == 12345 ? 1 : 0;
}
