// amd-regress-20261127: memory read throughput of a set of CPU cores (a health check of a test machine).
// Each thread is pinned to one CPU of the list. It allocates its own buffer and writes it once, so Linux places the
// buffer on the NUMA node (the memory of one CPU socket) of that CPU. Then all threads start together and read
// their buffers again and again for SECONDS seconds. The buffer is much larger than the CPU caches, so the rate is
// the rate of the memory behind the caches.
// Output: one line per thread "cpu <n> node <n> <GB/s>" and one line "total <GB/s> for <n> threads".
// Build: gcc -O3 -march=znver3 -pthread membw.c -o membw     Usage: ./membw SECONDS MIB_PER_THREAD CPULIST
#define _GNU_SOURCE
#include <pthread.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>

static size_t bytes;
static double seconds;
static pthread_barrier_t barrier;
typedef struct { int cpu, node; double gbps; uint64_t sum; } arg_t;

static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + 1e-9 * t.tv_nsec; }

static void *work(void *p) {
  arg_t *a = p;
  cpu_set_t s;
  CPU_ZERO(&s); CPU_SET(a->cpu, &s);
  pthread_setaffinity_np(pthread_self(), sizeof s, &s);
  uint64_t *m;
  if (posix_memalign((void **)&m, 2u << 20, bytes)) { a->gbps = -1; pthread_barrier_wait(&barrier); return NULL; }
  size_t n = bytes / 8;
  for (size_t i = 0; i < n; i++) m[i] = i;  // first write: the pages are placed on the node of this CPU
  int node = -1;
  // get_mempolicy with MPOL_F_NODE | MPOL_F_ADDR (flags 3) returns the node that holds the page at this address.
  if (syscall(SYS_get_mempolicy, &node, NULL, 0, m + n / 2, 3) != 0) node = -1;
  a->node = node;
  pthread_barrier_wait(&barrier);
  double t0 = now(), t;
  uint64_t sum = 0, loops = 0;
  do {
    for (size_t i = 0; i < n; i++) sum += m[i];
    loops++;
    t = now();
  } while (t - t0 < seconds);
  a->gbps = loops * (double)bytes / (t - t0) / 1e9;
  a->sum = sum;
  free(m);
  return NULL;
}

int main(int argc, char **argv) {
  if (argc != 4) { fprintf(stderr, "usage: %s SECONDS MIB_PER_THREAD CPULIST\n", argv[0]); return 2; }
  seconds = atof(argv[1]);
  bytes = (size_t)atol(argv[2]) << 20;
  int cpus[1024], n = 0;
  for (char *tok = strtok(argv[3], ","); tok && n < 1024; tok = strtok(NULL, ",")) {
    int a, b;
    if (sscanf(tok, "%d-%d", &a, &b) == 2) { for (int c = a; c <= b && n < 1024; c++) cpus[n++] = c; }
    else cpus[n++] = atoi(tok);
  }
  pthread_t th[1024];
  arg_t args[1024];
  pthread_barrier_init(&barrier, NULL, n);
  for (int i = 0; i < n; i++) { args[i] = (arg_t){cpus[i], -1, 0, 0}; pthread_create(&th[i], NULL, work, &args[i]); }
  double total = 0;
  uint64_t sum = 0;
  for (int i = 0; i < n; i++) {
    pthread_join(th[i], NULL);
    printf("cpu %d node %d %.2f\n", args[i].cpu, args[i].node, args[i].gbps);
    total += args[i].gbps; sum += args[i].sum;
  }
  printf("total %.1f GB/s for %d threads (check value %llu)\n", total, n, (unsigned long long)sum);
  return 0;
}
