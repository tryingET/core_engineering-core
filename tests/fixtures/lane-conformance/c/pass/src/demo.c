#include "demo/demo.h"

#include <pthread.h>
#include <vendored.h>

typedef struct job {
    int n;
    long sum;
} job;

static void *run(void *arg) {
    job *j = (job *)arg;
    for (int i = 1; i <= j->n; i++) {
        j->sum += i;
    }
    return NULL;
}

int demo_sum_on_worker(int n, long *out) {
    job j = {n, vendored_zero(n)};
    pthread_t t;
    if (pthread_create(&t, NULL, run, &j) != 0) {
        return -1;
    }
    pthread_join(t, NULL);
    *out = j.sum;
    return 0;
}
