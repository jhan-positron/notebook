/* kvmini_dec.c - LAB COPY of kvmini_var.c with the softmax step as a function (smx) and a decoy pass (DECOY,
 * DECOY_OFF). The clean program is kvmini.c.
 * kvmini.c - a small program in which the place of one thread-local array decides how fast a loop over
 * OTHER memory runs. Written for the AMD EPYC 9654 (Zen 4 core); it is the short form of kvhello.c.
 *
 * Every thread repeats a "visit" (the work of tron's attention kernel on one page of 64 key tokens):
 *   1. row loop: 64 K rows of 256 bytes, each against 16 query rows -> 1,024 scores, stored into array S
 *   2. softmax step: exp of the scores, written into array W; then weighted sums over the V rows
 * K and V rows lie in a large area (128 MiB per thread). Every visit jumps 211 blocks ahead, so the next K rows
 * are never in the cache. S, Q (the query rows) and W are 4,096-byte arrays in thread-local storage.
 *
 * The two settings differ ONLY in the offset of W inside its memory page. The row loop does not touch W.
 * Measured on andoria-07 (2 x EPYC 9654) on 2026-12-04 with 24 threads, 2 per third-level cache group:
 *   W 704 bytes above the offset of S (3,008) against 704 bytes below it (1,600): visit +1.8 to +2.2 %,
 *   all of it in the row loop (3,429 against 3,314 ns); equal offsets: +0.07 %; with a prefetch request
 *   8 rows ahead: +0.32 %; 1 thread and 12 threads (1 per cache group): no loss.
 *
 * What the effect needs (tests with kvhello on the same day):
 *   - the K and V rows on 1 GiB pages (the program asks for them; it warns when it does not get them),
 *   - an area that does not fit the caches, and 2 busy threads per third-level cache group,
 *   - the V sums of step 2 kept in registers. Check the output: step 2 takes about 2.6 us per visit on the
 *     EPYC 9654. When the compiler keeps a sum in a stack slot, step 2 takes 3.5 us or more and the effect is
 *     gone. That is why batch() is marked noinline (gcc 11.4 then uses the registers zmm16 to zmm31).
 *
 * build: gcc -O2 -pthread -mavx512f -mavx512bw -mavx512dq -mavx512vl -mavx512bf16 -mfma kvmini.c -o kvmini -lm
 * run:   ./kvmini CPU-LIST [SLOW-W-OFFSET [FAST-W-OFFSET [PREFETCH-ROWS]]]
 *        e.g. ./kvmini 98-99,106-107,114-115,122-123,130-131,138-139,146-147,154-155,162-163,170-171,178-179,186-187
 */
#define _GNU_SOURCE
#include <immintrin.h>
#include <math.h>
#include <pthread.h>
#include <sched.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <time.h>
#include <x86intrin.h>

enum {
  TOK = 64, ROW = 256, HEADS = 16,     /* 64 key tokens, 256 bytes per row, 16 query rows */
  KBYTES = TOK * ROW, KV = 2 * KBYTES, /* one block: 16 KiB of K rows, then 16 KiB of V rows */
  PAGE = 4096, WIN = 3 * PAGE,
  BLOCKS = 4096, JUMP = 211,           /* 128 MiB per thread; the next visit is 211 blocks ahead */
  VISITS = 1024, ROUNDS = 30,          /* visits per batch; rounds of slow, fast, fast, slow */
  S_OFF = 2304                         /* offset of S and of Q inside their memory pages */
};

static __thread char pool[5 * WIN] __attribute__((aligned(64))); /* room for S, Q, W, a scratch row and W2 */

#ifndef DECOY /* 0: no decoy pass. 1: a decoy pass after the softmax step. 2: a decoy pass before it. */
#define DECOY 0
#endif
#ifndef DECOY_OFF /* offset of the decoy array W2 inside its memory page */
#define DECOY_OFF 1600
#endif

#ifndef EXTRA /* test step after the softmax step of every visit, see extra() */
#define EXTRA 0
#endif
static __thread char scrub[8 * PAGE] __attribute__((aligned(64)));
static __thread float g_sink;

/* EXTRA=1: read every line of W, rising. 2: flush every line of W from the caches. 3: read every line of W,
 * falling. 4: read every line of S, rising. 5: read 512 lines of a private 32 KiB buffer in a fixed mixed order
 * (every set of the first-level cache gets 8 other lines). */
static inline void extra(float *S, float *W) {
  (void)S; (void)W;
#if EXTRA == 1
  for (int j = 0; j < HEADS * TOK; j += 16) g_sink += *(volatile float *)(W + j);
#elif EXTRA == 2
  for (int j = 0; j < HEADS * TOK; j += 16) _mm_clflushopt(W + j);
#elif EXTRA == 3
  for (int j = HEADS * TOK - 16; j >= 0; j -= 16) g_sink += *(volatile float *)(W + j);
#elif EXTRA == 4
  for (int j = 0; j < HEADS * TOK; j += 16) g_sink += *(volatile float *)(S + j);
#elif EXTRA == 5
  for (unsigned j = 0, x = 1; j < 512; j++, x = (x * 261 + 79) & 511) g_sink += *(volatile float *)(scrub + 64 * x);
#endif
}

#ifndef WROW /* row of W that query row o uses. A test build can change the order: -D'WROW(o)=(HEADS-1-(o))' */
#define WROW(o) (o)
#endif

typedef struct {
  int cpu;
  char *kv;
  __m512i *qsrc;
  float *vstar, mstar[HEADS], sstar[HEADS];
  float *vstar2, mstar2[HEADS], sstar2[HEADS]; /* running sums of the decoy pass */
  size_t pos;
  uint64_t rows, rest; /* ticks of the last batch: row loop, softmax step with the V sums */
} worker_t;

static worker_t *g_w;
static int g_threads, g_prefetch;
static _Atomic int g_epoch, g_done, g_w_off; /* g_w_off < 0 ends the threads */

/* Address inside the window whose low 12 bits equal off. */
static void *place(char *win, int off) {
  uintptr_t b = (uintptr_t)win;
  return (void *)(b + (((uintptr_t)off - (b & (PAGE - 1))) & (PAGE - 1)));
}

static __m512 exp512(__m512 x) {
  x = _mm512_max_ps(x, _mm512_set1_ps(-87.0f));
  __m512 n = _mm512_roundscale_ps(_mm512_mul_ps(x, _mm512_set1_ps(1.44269504f)), 8);
  __m512 r = _mm512_fnmadd_ps(n, _mm512_set1_ps(0.693359375f), x);
  r = _mm512_fnmadd_ps(n, _mm512_set1_ps(-2.12194440e-4f), r);
  __m512 p = _mm512_set1_ps(1.9875691500e-4f);
  p = _mm512_fmadd_ps(p, r, _mm512_set1_ps(1.3981999507e-3f));
  p = _mm512_fmadd_ps(p, r, _mm512_set1_ps(8.3334519073e-3f));
  p = _mm512_fmadd_ps(p, r, _mm512_set1_ps(4.1665795894e-2f));
  p = _mm512_fmadd_ps(p, r, _mm512_set1_ps(1.6666665459e-1f));
  p = _mm512_fmadd_ps(p, r, _mm512_set1_ps(5.0000001201e-1f));
  p = _mm512_fmadd_ps(p, _mm512_mul_ps(r, r), _mm512_add_ps(r, _mm512_set1_ps(1.0f)));
  return _mm512_scalef_ps(p, n);
}

/* The softmax step of one visit as its own function, so that a decoy pass runs the SAME instructions. */
static __attribute__((noinline)) void smx(const float *S, float *W, float *scr, const char *V, float *vstar,
                                          float *mstar, float *sstar, int was_valid) {
  const __m512 scale = _mm512_set1_ps(0.08838834764f); /* 1 / sqrt(128) */
  const __m512i hi16 = _mm512_set1_epi32((int)0xffff0000);
  /* 2. The softmax step, per query row: scale, maximum, exp into W, weighted sum over the V rows. */
  for (int o = 0; o < HEADS; o++) {
    const float *s = S + o * TOK;
    float *e = W + WROW(o) * TOK;
    __m512 s0 = _mm512_mul_ps(_mm512_load_ps(s), scale), s1 = _mm512_mul_ps(_mm512_load_ps(s + 16), scale);
    __m512 s2 = _mm512_mul_ps(_mm512_load_ps(s + 32), scale), s3 = _mm512_mul_ps(_mm512_load_ps(s + 48), scale);
    float m = _mm512_reduce_max_ps(_mm512_max_ps(_mm512_max_ps(s0, s1), _mm512_max_ps(s2, s3)));
    if (was_valid && mstar[o] > m) m = mstar[o];
    const __m512 mm = _mm512_set1_ps(m);
    __m512 e0 = exp512(_mm512_sub_ps(s0, mm)), e1 = exp512(_mm512_sub_ps(s1, mm));
    __m512 e2 = exp512(_mm512_sub_ps(s2, mm)), e3 = exp512(_mm512_sub_ps(s3, mm));
    _mm512_store_ps(e, e0);
    _mm512_store_ps(e + 16, e1);
    _mm512_store_ps(e + 32, e2);
    _mm512_store_ps(e + 48, e3);
    float esum = _mm512_reduce_add_ps(_mm512_add_ps(_mm512_add_ps(e0, e1), _mm512_add_ps(e2, e3)));
    __m512 t0 = _mm512_setzero_ps(), t1 = t0, t2 = t0, t3 = t0, t4 = t0, t5 = t0, t6 = t0, t7 = t0;
    for (int i = 0; i < TOK; i += 2) { /* two V rows share one pair row of 512 bytes */
      __m512i lo = _mm512_srli_epi32(_mm512_castps_si512(_mm512_set1_ps(e[i])), 16);
      __m512i hi = _mm512_castps_si512(_mm512_set1_ps(e[i + 1]));
      __m512bh sc = (__m512bh)_mm512_ternarylogic_epi32(lo, hi, hi16, 0xF0 | (0xCC & 0xAA));
      const char *tile = V + (size_t)i * ROW;
      t0 = _mm512_dpbf16_ps(t0, (__m512bh)_mm512_load_si512(tile + 0), sc);
      t1 = _mm512_dpbf16_ps(t1, (__m512bh)_mm512_load_si512(tile + 64), sc);
      t2 = _mm512_dpbf16_ps(t2, (__m512bh)_mm512_load_si512(tile + 128), sc);
      t3 = _mm512_dpbf16_ps(t3, (__m512bh)_mm512_load_si512(tile + 192), sc);
      t4 = _mm512_dpbf16_ps(t4, (__m512bh)_mm512_load_si512(tile + 256), sc);
      t5 = _mm512_dpbf16_ps(t5, (__m512bh)_mm512_load_si512(tile + 320), sc);
      t6 = _mm512_dpbf16_ps(t6, (__m512bh)_mm512_load_si512(tile + 384), sc);
      t7 = _mm512_dpbf16_ps(t7, (__m512bh)_mm512_load_si512(tile + 448), sc);
    }
    _mm512_store_ps(scr + 0, t0);
    _mm512_store_ps(scr + 16, t1);
    _mm512_store_ps(scr + 32, t2);
    _mm512_store_ps(scr + 48, t3);
    _mm512_store_ps(scr + 64, t4);
    _mm512_store_ps(scr + 80, t5);
    _mm512_store_ps(scr + 96, t6);
    _mm512_store_ps(scr + 112, t7);
    float *vs = vstar + o * 128;
    const __m512 cc = _mm512_set1_ps(was_valid ? expf(mstar[o] - m) : 0.0f);
    for (int j = 0; j < 128; j += 16)
      _mm512_store_ps(vs + j, _mm512_fmadd_ps(_mm512_load_ps(vs + j), cc, _mm512_load_ps(scr + j)));
    sstar[o] = (was_valid ? sstar[o] * _mm512_cvtss_f32(cc) : 0.0f) + esum;
    mstar[o] = m;
  }
}

static __attribute__((noinline)) void batch(worker_t *w, int w_off) {
  float *S = place(pool + 0 * WIN, S_OFF);
  __m512i *Q = place(pool + 1 * WIN, S_OFF);
  float *W = place(pool + 2 * WIN, w_off);
  float *scr = place(pool + 3 * WIN, 1024);
  float *W2 = place(pool + 4 * WIN, DECOY_OFF);
  (void)W2;
  uint64_t rows = 0, rest = 0;
  for (int v = 0; v < VISITS; v++) {
    const char *K = w->kv + w->pos * KV, *V = K + KBYTES;
    w->pos = (w->pos + JUMP) % BLOCKS;
    const int was_valid = (v % 8) != 0;
    uint64_t t0 = __rdtsc();
    for (int j = 0; j < HEADS * TOK; j += 16) _mm512_store_ps(S + j, _mm512_set1_ps(-INFINITY));
    for (int j = 0; j < HEADS * 4; j++) _mm512_store_si512(Q + j, _mm512_load_si512(w->qsrc + j));
    /* 1. The row loop: 16 dot products per K row, one float store into S each. It never touches W. */
    for (int i = 0; i < TOK; i++) {
      const char *k = K + (size_t)i * ROW;
      if (g_prefetch)
        for (int c = 0; c < ROW; c += 64) _mm_prefetch(k + (size_t)g_prefetch * ROW + c, _MM_HINT_T0);
      for (int o = 0; o < HEADS; o++) {
        const __m512i *q = Q + o * 4;
        __m512 a = _mm512_dpbf16_ps(_mm512_setzero_ps(), (__m512bh)_mm512_load_si512(q + 0), (__m512bh)_mm512_load_si512(k + 0));
        __m512 b = _mm512_dpbf16_ps(_mm512_setzero_ps(), (__m512bh)_mm512_load_si512(q + 1), (__m512bh)_mm512_load_si512(k + 64));
        a = _mm512_dpbf16_ps(a, (__m512bh)_mm512_load_si512(q + 2), (__m512bh)_mm512_load_si512(k + 128));
        b = _mm512_dpbf16_ps(b, (__m512bh)_mm512_load_si512(q + 3), (__m512bh)_mm512_load_si512(k + 192));
        S[o * TOK + i] = _mm512_reduce_add_ps(_mm512_add_ps(a, b));
      }
    }
    uint64_t t1 = __rdtsc();
    /* 2. The softmax step (function smx). DECOY=2: a decoy pass before it. DECOY=1: a decoy pass after it.
     *    The decoy pass runs the same code on the same S, scratch row and V rows, but writes its exp results
     *    into the array W2 at the fixed offset DECOY_OFF, and keeps its own running sums. */
#if DECOY == 2
    smx(S, W2, scr, V, w->vstar2, w->mstar2, w->sstar2, was_valid);
#endif
    smx(S, W, scr, V, w->vstar, w->mstar, w->sstar, was_valid);
#if DECOY == 1
    smx(S, W2, scr, V, w->vstar2, w->mstar2, w->sstar2, was_valid);
#endif
    extra(S, W);
    uint64_t t2 = __rdtsc();
    rows += t1 - t0;
    rest += t2 - t1;
  }
  w->rows = rows;
  w->rest = rest;
}

static void *worker(void *arg) {
  worker_t *w = arg;
  cpu_set_t cs;
  CPU_ZERO(&cs);
  CPU_SET(w->cpu, &cs);
  if (pthread_setaffinity_np(pthread_self(), sizeof cs, &cs)) exit(2);
  memset(pool, 0, sizeof pool);
  uint64_t x = 0x9e3779b97f4a7c15ull * (uint64_t)(w->cpu + 1);
  uint16_t *p = (uint16_t *)w->kv; /* first touch on this CPU: bf16 values in (-1, 1) */
  for (size_t i = 0; i < (size_t)BLOCKS * KV / 2 + HEADS * ROW / 2; i++) {
    x ^= x << 13; x ^= x >> 7; x ^= x << 17;
    float f = (float)((int64_t)(x >> 40) - (1 << 23)) / (float)(1 << 23);
    uint32_t u;
    memcpy(&u, &f, 4);
    if (i < (size_t)BLOCKS * KV / 2) p[i] = (uint16_t)(u >> 16);
    else ((uint16_t *)w->qsrc)[i - (size_t)BLOCKS * KV / 2] = (uint16_t)(u >> 16);
  }
  memset(w->vstar, 0, HEADS * 128 * 4);
  memset(w->vstar2, 0, HEADS * 128 * 4);
  int seen = 0;
  for (;;) {
    atomic_fetch_add(&g_done, 1);
    while (atomic_load(&g_epoch) == seen) _mm_pause(); /* all threads start a batch together */
    seen = atomic_load(&g_epoch);
    int off = atomic_load(&g_w_off);
    if (off < 0) return NULL;
    batch(w, off);
  }
}

static void run(int w_off, double *rows, double *rest) { /* one batch on all threads; ticks per visit */
  while (atomic_load(&g_done) < g_threads) _mm_pause();
  atomic_store(&g_done, 0);
  atomic_store(&g_w_off, w_off);
  atomic_fetch_add(&g_epoch, 1);
  while (atomic_load(&g_done) < g_threads) _mm_pause();
  uint64_t a = 0, b = 0;
  for (int i = 0; i < g_threads; i++) { a += g_w[i].rows; b += g_w[i].rest; }
  *rows = (double)a / g_threads / VISITS;
  *rest = (double)b / g_threads / VISITS;
}

int main(int argc, char **argv) {
  if (argc < 2) { fprintf(stderr, "usage: kvmini CPU-LIST [SLOW-W [FAST-W [PREFETCH-ROWS]]]\n"); return 2; }
  int cpus[1024], n = 0;
  for (char *tok = strtok(argv[1], ","); tok; tok = strtok(NULL, ",")) {
    int a, b;
    if (sscanf(tok, "%d-%d", &a, &b) != 2) b = a = atoi(tok);
    for (int c = a; c <= b && n < 1024; c++) cpus[n++] = c;
  }
  const int off[2] = {argc > 2 ? atoi(argv[2]) : S_OFF + 704, argc > 3 ? atoi(argv[3]) : S_OFF - 704};
  g_prefetch = argc > 4 ? atoi(argv[4]) : 0;
  g_threads = n;
  size_t bytes = (size_t)n * BLOCKS * KV, gb = (bytes + (1ull << 30) - 1) >> 30 << 30;
  char *kv = mmap(NULL, gb, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_HUGETLB | (30 << 26), -1, 0);
  const char *kind = "1 GiB pages";
  if (kv == MAP_FAILED) { /* no 1 GiB pages: plain memory, with transparent huge pages if the system gives them */
    kv = mmap(NULL, gb, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (kv == MAP_FAILED) { perror("mmap"); return 2; }
    madvise(kv, gb, MADV_HUGEPAGE);
    kind = "plain memory (transparent huge pages if enabled)";
    fprintf(stderr, "kvmini: no 1 GiB pages. The effect was seen only with the K and V rows on 1 GiB pages.\n");
  }
  g_w = calloc((size_t)n, sizeof *g_w);
  for (int i = 0; i < n; i++) {
    g_w[i].cpu = cpus[i];
    g_w[i].kv = kv + (size_t)i * BLOCKS * KV;
    if (posix_memalign((void **)&g_w[i].qsrc, 64, HEADS * ROW) || posix_memalign((void **)&g_w[i].vstar, 64, HEADS * 128 * 4) ||
        posix_memalign((void **)&g_w[i].vstar2, 64, HEADS * 128 * 4)) return 2;
    pthread_t th;
    if (pthread_create(&th, NULL, worker, &g_w[i])) return 2;
  }
  struct timespec ts0, ts1; /* ticks of the time stamp counter per nanosecond */
  clock_gettime(CLOCK_MONOTONIC, &ts0);
  uint64_t c0 = __rdtsc();
  double r, s;
  for (int i = 0; i < 4; i++) run(off[i & 1], &r, &s); /* warm-up, also fills the gap of the first touch */
  clock_gettime(CLOCK_MONOTONIC, &ts1);
  double tick_ns = ((ts1.tv_sec - ts0.tv_sec) * 1e9 + (ts1.tv_nsec - ts0.tv_nsec)) / (double)(__rdtsc() - c0);
  double sum[2][2] = {{0, 0}, {0, 0}}, d1 = 0, d2 = 0;
  for (int round = 0; round < ROUNDS; round++) {
    double v[2][2] = {{0, 0}, {0, 0}};
    static const int order[4] = {0, 1, 1, 0}; /* slow, fast, fast, slow */
    for (int i = 0; i < 4; i++) {
      run(off[order[i]], &r, &s);
      v[order[i]][0] += r / 2;
      v[order[i]][1] += s / 2;
    }
    for (int a = 0; a < 2; a++) for (int b = 0; b < 2; b++) sum[a][b] += v[a][b];
    double d = (v[0][0] + v[0][1]) - (v[1][0] + v[1][1]);
    d1 += d;
    d2 += d * d;
  }
  atomic_store(&g_w_off, -1);
  atomic_fetch_add(&g_epoch, 1);
  double mean = d1 / ROUNDS, sd = sqrt((d2 - ROUNDS * mean * mean) / (ROUNDS - 1)), ns = tick_ns / ROUNDS;
  double fast = (sum[1][0] + sum[1][1]) * ns;
  printf("kvmini: %d threads, %s, S and Q at offset %d, prefetch request %d rows ahead\n", n, kind, S_OFF, g_prefetch);
  printf("%-28s %12s %12s %12s\n", "ns per visit", "row loop", "softmax+V", "visit");
  printf("W at offset %4d (slow?)     %12.1f %12.1f %12.1f\n", off[0], sum[0][0] * ns, sum[0][1] * ns, (sum[0][0] + sum[0][1]) * ns);
  printf("W at offset %4d (fast?)     %12.1f %12.1f %12.1f\n", off[1], sum[1][0] * ns, sum[1][1] * ns, fast);
  printf("difference of the visit time: %+.1f ns = %+.2f %% (standard error %.2f %%, %d rounds)\n", mean * tick_ns,
      100 * mean * tick_ns / fast, 100 * sd / sqrt(ROUNDS) * tick_ns / fast, ROUNDS);
  return 0;
}
