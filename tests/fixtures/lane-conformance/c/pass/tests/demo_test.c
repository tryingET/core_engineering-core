#include "demo/demo.h"

int main(void) {
    long sum = 0;
    return (demo_sum_on_worker(4, &sum) == 0 && sum == 10) ? 0 : 1;
}
