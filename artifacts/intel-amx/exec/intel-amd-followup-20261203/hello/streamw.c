/* streamw.c - the stream threads of kvmini4_load3.c as a program of their own (2026-12-04).
 * It is the load for a counter run of another program: the counters then count that program only.
 * usage: streamw SECONDS MODE CPU-LIST
 *   MODE  read  read 48 MiB per thread again and again
 *         fill  write it with ordinary 64-byte stores (each line is read from memory first, then written back)
 *         nt    write it with non-temporal 64-byte stores (no read of the line)
 *         copy  copy the first 24 MiB into the second 24 MiB with ordinary stores
 * It ends after SECONDS or at SIGTERM, and prints the rate per thread in GB/s (1e9 bytes handled per second).
 * build: gcc -O2 -pthread -mavx512f streamw.c -o streamw
 */
#define _GNU_SOURCE
#include <immintrin.h>
#include <pthread.h>
#include <sched.h>
#include <signal.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

static _Atomic int g_stream_stop, g_stream_ready;
enum { STREAM_BYTES = 48 << 20, STREAM_CHUNK = 1 << 20 };
enum { ST_READ, ST_FILL, ST_NT, ST_COPY };
static int g_stream_mode;
typedef struct { int cpu; volatile uint64_t mib; } __attribute__((aligned(128))) stream_t;
static stream_t *g_s;

static void *stream_thread(void *arg) { /* the text of kvmini4_load3.c */
  stream_t *st = arg;
  cpu_set_t cs;
  CPU_ZERO(&cs);
  CPU_SET(st->cpu, &cs);
  if (pthread_setaffinity_np(pthread_self(), sizeof cs, &cs)) exit(2);
  uint64_t *m;
  const size_t n = STREAM_BYTES / 8, cn = STREAM_CHUNK / 8;
  if (posix_memalign((void **)&m, 2u << 20, STREAM_BYTES)) exit(2);
  for (size_t i = 0; i < n; i++) m[i] = i; /* first touch on this CPU */
  atomic_fetch_add(&g_stream_ready, 1);
  uint64_t sum = 0, k = 0;
  while (!atomic_load(&g_stream_stop))
    for (size_t c = 0; c < n; c += cn) { /* one MiB per step */
      uint64_t *p = m + c;
      if (g_stream_mode == ST_READ) {
        for (size_t i = 0; i < cn; i++) sum += p[i];
      } else if (g_stream_mode == ST_FILL) {
        const __m512i v = _mm512_set1_epi64((long long)++k);
        for (size_t i = 0; i < cn; i += 8) _mm512_store_si512((void *)(p + i), v);
      } else if (g_stream_mode == ST_NT) {
        const __m512i v = _mm512_set1_epi64((long long)++k);
        for (size_t i = 0; i < cn; i += 8) _mm512_stream_si512((void *)(p + i), v);
      } else { /* ST_COPY: MiB c of the first half goes to MiB c of the second half */
        if (c >= n / 2) break;
        const uint64_t *src = p;
        uint64_t *dst = p + n / 2;
        for (size_t i = 0; i < cn; i += 8) _mm512_store_si512((void *)(dst + i), _mm512_load_si512((const void *)(src + i)));
      }
      st->mib++;
    }
  __asm__ volatile("" : : "r"(sum));
  return NULL;
}

static volatile sig_atomic_t g_term;
static void on_term(int s) { (void)s; g_term = 1; }

int main(int argc, char **argv) {
  if (argc < 4) { fprintf(stderr, "usage: streamw SECONDS read|fill|nt|copy CPU-LIST\n"); return 2; }
  const double secs = atof(argv[1]);
  static const char *const names[] = {"read", "fill", "nt", "copy"};
  for (g_stream_mode = 0; g_stream_mode < 4 && strcmp(argv[2], names[g_stream_mode]); g_stream_mode++) {}
  if (g_stream_mode == 4) { fprintf(stderr, "MODE must be read, fill, nt or copy\n"); return 2; }
  int scpus[1024], sn = 0;
  for (char *tok = strtok(argv[3], ","); tok; tok = strtok(NULL, ",")) {
    int a, b;
    if (sscanf(tok, "%d-%d", &a, &b) != 2) b = a = atoi(tok);
    for (int c = a; c <= b && sn < 1024; c++) scpus[sn++] = c;
  }
  if (posix_memalign((void **)&g_s, 128, (size_t)(sn + 1) * sizeof *g_s)) return 2;
  memset(g_s, 0, (size_t)(sn + 1) * sizeof *g_s);
  signal(SIGTERM, on_term);
  signal(SIGINT, on_term);
  for (int i = 0; i < sn; i++) {
    pthread_t th;
    g_s[i].cpu = scpus[i];
    if (pthread_create(&th, NULL, stream_thread, &g_s[i])) return 2;
  }
  while (atomic_load(&g_stream_ready) < sn) usleep(1000);
  static uint64_t mib0[1024];
  struct timespec t0, t1;
  for (int i = 0; i < sn; i++) mib0[i] = g_s[i].mib;
  clock_gettime(CLOCK_MONOTONIC, &t0);
  for (;;) {
    usleep(100000);
    clock_gettime(CLOCK_MONOTONIC, &t1);
    if (g_term || (t1.tv_sec - t0.tv_sec) + 1e-9 * (t1.tv_nsec - t0.tv_nsec) >= secs) break;
  }
  const double tsec = (t1.tv_sec - t0.tv_sec) + 1e-9 * (t1.tv_nsec - t0.tv_nsec);
  double tot = 0, lo = 0, hi = 0;
  static double rate[1024];
  for (int i = 0; i < sn; i++) {
    rate[i] = (double)(g_s[i].mib - mib0[i]) * 1048576.0 / 1e9 / tsec;
    tot += rate[i];
    if (!i || rate[i] < lo) lo = rate[i];
    if (!i || rate[i] > hi) hi = rate[i];
  }
  atomic_store(&g_stream_stop, 1);
  printf("streamw: mode %s, %d threads, %.1f s: mean %.2f GB/s per thread (lowest %.2f, highest %.2f), total %.1f GB/s handled\n",
      argv[2], sn, tsec, sn ? tot / sn : 0, lo, hi, tot);
  printf("per thread, GB/s (cpu:rate):");
  for (int i = 0; i < sn; i++) printf(" %d:%.2f", g_s[i].cpu, rate[i]);
  printf("\n");
  fflush(stdout);
  return 0;
}
