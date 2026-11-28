#ifndef DEMO_DEMO_H
#define DEMO_DEMO_H

/* Sum 1..n on a worker thread; returns 0 and stores the sum, or -1 when the thread cannot start. */
int demo_sum_on_worker(int n, long *out);

#endif /* DEMO_DEMO_H */
