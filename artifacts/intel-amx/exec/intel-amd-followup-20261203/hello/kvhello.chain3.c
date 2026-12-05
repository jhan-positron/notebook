/* kvhello.c - a small test program for one question:
 *
 *   Does the place of a per-thread work array inside a 4,096-byte memory page
 *   change the speed of a loop that reads rows from a large buffer?
 *
 * tron's software attention kernel (apply_page_tok in
 * h/tron/models/self_attention.hpp) shows such an effect on the AMD EPYC 9654.
 * This program imitates that kernel in steps. Each level adds one property:
 *
 *   -L 0  hello      per 256-byte row: one sum of the row, one result stored
 *                    in the work array S
 *   -L 1  16 stores  per row: 16 results, stored 256 bytes apart
 *                    (tron: s_pages[o][i]); the row is read 16 times
 *   -L 2  dots       the 16 results are bf16 dot products (4 x VDPBF16PS)
 *                    against 16 query copies Q (tron: dot_q, 4,096 bytes).
 *                    Per visit of 64 rows: S is filled with -inf and Q is
 *                    built again, as in tron
 *   -L 3  softmax+V  after the 64 rows of a visit: the softmax step (scale,
 *                    max, exp, written in place into S) and, per query head,
 *                    one weighted sum over the 64 V rows (16 passes over
 *                    16 KiB), then the update of the per-head result
 *
 * One "kv block" is 32 KiB: 64 K rows of 256 bytes, then 64 V rows of 256
 * bytes (tron: detail::kv_block). One "visit" works on one kv block.
 *
 * The arrays S, Q and W (W = a separate array for the exp results, option -x)
 * are placed at a chosen offset modulo 4,096 inside a per-thread pool. The
 * pool is a thread-local variable (default), a stack array, or heap memory.
 * The program switches between the settings every batch of visits, so all
 * settings see the same machine state.
 *
 * Build:
 *   gcc -O2 -pthread -mavx512f -mavx512bw -mavx512dq -mavx512vl \
 *       -mavx512bf16 -mfma kvhello.c -o kvhello -lm
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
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
#include <unistd.h>
#include <x86intrin.h>

enum {
  ROW = 256,            /* bytes of one K row or V row (128 bf16 values) */
  TOK = 64,             /* rows per visit (tron: tokens per KV page) */
  HEADS = 16,           /* results per row (tron: query heads per KV head) */
  BLK = 16,             /* rows per timed block: 16 x 256 bytes = 4,096 bytes of K */
  KBYTES = TOK * ROW,   /* 16 KiB */
  KVBYTES = 2 * KBYTES, /* one kv block: K then V */
  PAGE = 4096,
  WIN = 3 * PAGE,       /* room to place one 4,096-byte array at any offset */
  POOL = 4 * WIN        /* windows for S, Q, W and the scratch row */
};

enum {                  /* features, set by the level or by -f */
  F_STORE16 = 1,        /* 16 results per row instead of 1 */
  F_DOT = 2,            /* bf16 dot products against Q instead of plain sums */
  F_INIT = 4,           /* fill S with -inf at the start of a visit */
  F_MKQ = 8,            /* build Q again at the start of a visit */
  F_EXP = 16,           /* softmax step: scale, max, exp */
  F_V = 32,             /* weighted sums over the V rows */
  F_VSTAR = 64          /* update of the per-head result */
};

static __thread char tls_pool[POOL] __attribute__((aligned(64)));

struct setting {
  int s, q, w; /* wanted offsets modulo 4,096 of S, Q and W */
};

static int g_level = 3, g_feat = -1, g_threads = 1, g_place = 0, g_expsep = 0;
static int g_prefetch = 0, g_scr_off = 1024, g_pages = 0, g_spin = 1;
static size_t g_blocks = 4096, g_stride = 1, g_batch = 512, g_reps = 20, g_calls = 8;
static size_t g_kvoff = 0, g_warm = 2;
static const char *g_hpath = NULL, *g_dump = NULL;
static struct setting g_set[512];
static int g_nset = 0;
static int g_cpus[1024], g_ncpus = 0;
static double g_tsc_hz = 0;

struct result {
  uint64_t pre, k, smv, wall, nblk, slow15, slow20, bpos[4];
  double check;
};

typedef struct {
  int id, cpu;
  pthread_t th;
  char *kv;        /* g_blocks kv blocks of this thread */
  char *heap_pool; /* pool for -p heap */
  __m512i *qsrc;   /* the query vectors: 16 heads x 256 bytes */
  float *vstar;    /* per-head result: 16 x 128 floats */
  float mstar[HEADS], sstar[HEADS];
  size_t pos;      /* next kv block */
  uint64_t thr15, thr20;
  uint32_t *samples; /* block ticks of a batch, when wanted */
  size_t nsamples, cap;
  struct result r;
  uintptr_t addr_s, addr_q, addr_w, addr_pool;
} worker_t;

static worker_t *g_w;
static _Atomic int g_epoch = 0, g_done = 0, g_ready = 0;
static _Atomic int g_cur = 0; /* setting of the batch; -1 = stop; -2 = warm-up */

static void die(const char *msg) {
  fprintf(stderr, "kvhello: %s: %s\n", msg, strerror(errno));
  exit(2);
}

/* Address inside the window whose low 12 bits equal 'off'. */
static inline void *place(char *win, int off) {
  uintptr_t b = (uintptr_t)win;
  return (void *)(b + (((uintptr_t)off - (b & (PAGE - 1))) & (PAGE - 1)));
}

static uint64_t g_seed = 0x9e3779b97f4a7c15ull;
static inline uint64_t rnd(uint64_t *s) {
  uint64_t x = *s;
  x ^= x << 13;
  x ^= x >> 7;
  x ^= x << 17;
  return *s = x;
}

/* A bf16 value in (-1, 1): the upper 16 bits of a float. */
static inline uint16_t rnd_bf16(uint64_t *s) {
  float f = (float)((int64_t)(rnd(s) >> 40) - (1 << 23)) / (float)(1 << 23);
  uint32_t u;
  memcpy(&u, &f, 4);
  return (uint16_t)(u >> 16);
}

static inline __m512 exp512(__m512 x) {
  x = _mm512_max_ps(x, _mm512_set1_ps(-87.0f));
  __m512 n = _mm512_roundscale_ps(_mm512_mul_ps(x, _mm512_set1_ps(1.44269504f)),
      _MM_FROUND_TO_NEAREST_INT | _MM_FROUND_NO_EXC);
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

/* The softmax step and the weighted sums over the V rows, for the 16 heads
 * of one visit. S holds the scores, W receives the exp results (W == S when
 * the step works in place, as tron does). */
static inline void softmax_v(worker_t *w, float *S, float *W, float *scr, const char *V,
    int was_valid, int feat) {
  const __m512 scale = _mm512_set1_ps(0.08838834764f); /* 1 / sqrt(128) */
  const __m512i hi16 = _mm512_set1_epi32((int)0xffff0000);
  for (int o = 0; o < HEADS; o++) {
    float *s = S + o * TOK, *e = W + o * TOK;
    __m512 s0 = _mm512_mul_ps(_mm512_load_ps(s + 0), scale);
    __m512 s1 = _mm512_mul_ps(_mm512_load_ps(s + 16), scale);
    __m512 s2 = _mm512_mul_ps(_mm512_load_ps(s + 32), scale);
    __m512 s3 = _mm512_mul_ps(_mm512_load_ps(s + 48), scale);
    float m = _mm512_reduce_max_ps(_mm512_max_ps(_mm512_max_ps(s0, s1), _mm512_max_ps(s2, s3)));
    if (was_valid && w->mstar[o] > m) m = w->mstar[o];
    const __m512 mm = _mm512_set1_ps(m);
    __m512 e0 = exp512(_mm512_sub_ps(s0, mm)), e1 = exp512(_mm512_sub_ps(s1, mm));
    __m512 e2 = exp512(_mm512_sub_ps(s2, mm)), e3 = exp512(_mm512_sub_ps(s3, mm));
    _mm512_store_ps(e + 0, e0);
    _mm512_store_ps(e + 16, e1);
    _mm512_store_ps(e + 32, e2);
    _mm512_store_ps(e + 48, e3);
    float esum = _mm512_reduce_add_ps(_mm512_add_ps(_mm512_add_ps(e0, e1), _mm512_add_ps(e2, e3)));
    if (!(feat & F_V)) {
      w->sstar[o] = esum;
      w->mstar[o] = m;
      continue;
    }
    /* Weighted sum over the V rows. Two rows share one 512-byte pair row
     * (tron: the VNNI packed V plane), and the weights of the two rows are
     * packed into one bf16 vector. */
    __m512 t0 = _mm512_setzero_ps(), t1 = t0, t2 = t0, t3 = t0, t4 = t0, t5 = t0, t6 = t0, t7 = t0;
    for (int i = 0; i < TOK; i += 2) {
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
    if (feat & F_VSTAR) {
      float *vs = w->vstar + o * 128;
      if (was_valid) {
        float c = expf(w->mstar[o] - m);
        const __m512 cc = _mm512_set1_ps(c);
        for (int j = 0; j < 128; j += 16)
          _mm512_store_ps(vs + j, _mm512_fmadd_ps(_mm512_load_ps(vs + j), cc, _mm512_load_ps(scr + j)));
        w->sstar[o] = w->sstar[o] * c + esum;
      } else {
        for (int j = 0; j < 128; j += 16) _mm512_store_ps(vs + j, _mm512_load_ps(scr + j));
        w->sstar[o] = esum;
      }
    } else {
      w->sstar[o] = esum;
    }
    w->mstar[o] = m;
  }
}

static void run_batch(worker_t *w, char *pool, const struct setting *st, size_t visits) {
  const int feat = g_feat;
  float *S = place(pool + 0 * WIN, st->s);
  __m512i *Q = place(pool + 1 * WIN, st->q);
  float *W = g_expsep ? (float *)place(pool + 2 * WIN, st->w) : S;
  float *scr = place(pool + 3 * WIN, g_scr_off);
  struct result r;
  memset(&r, 0, sizeof r);
  w->addr_s = (uintptr_t)S;
  w->addr_q = (uintptr_t)Q;
  w->addr_w = (uintptr_t)W;
  w->addr_pool = (uintptr_t)pool;
  w->nsamples = 0;
  const int nheads = (feat & F_STORE16) ? HEADS : 1;
  const int pf = g_prefetch;
  const uint64_t thr15 = w->thr15, thr20 = w->thr20;
  uint64_t tstart = __rdtsc();
  for (size_t v = 0; v < visits; v++) {
    const char *K = w->kv + w->pos * KVBYTES;
    const char *V = K + KBYTES;
    w->pos += g_stride;
    if (w->pos >= g_blocks) w->pos -= g_blocks;
    const int was_valid = (v % g_calls) != 0;
    uint64_t t0 = __rdtsc();
    if (feat & F_INIT) {
      const __m512 ninf = _mm512_set1_ps(-INFINITY);
      for (int j = 0; j < HEADS * TOK; j += 16) _mm512_store_ps(S + j, ninf);
    }
    if (feat & F_MKQ) {
      for (int j = 0; j < HEADS * 4; j++) _mm512_store_si512(Q + j, _mm512_load_si512(w->qsrc + j));
    }
    uint64_t t1 = __rdtsc();
    r.pre += t1 - t0;
    for (int b = 0; b < TOK / BLK; b++) {
      for (int i = b * BLK; i < (b + 1) * BLK; i++) {
        const char *k = K + (size_t)i * ROW;
        if (pf) {
          const char *ahead = k + (size_t)pf * ROW;
          _mm_prefetch(ahead, _MM_HINT_T0);
          _mm_prefetch(ahead + 64, _MM_HINT_T0);
          _mm_prefetch(ahead + 128, _MM_HINT_T0);
          _mm_prefetch(ahead + 192, _MM_HINT_T0);
        }
        if (feat & F_DOT) {
          for (int o = 0; o < HEADS; o++) {
            const __m512i *q = Q + o * 4;
            __m512bh y0 = (__m512bh)_mm512_load_si512(k + 0);
            __m512bh y1 = (__m512bh)_mm512_load_si512(k + 64);
            __m512bh y2 = (__m512bh)_mm512_load_si512(k + 128);
            __m512bh y3 = (__m512bh)_mm512_load_si512(k + 192);
            __m512 sum1 = _mm512_dpbf16_ps(_mm512_setzero_ps(), (__m512bh)_mm512_load_si512(q + 0), y0);
            __m512 sum2 = _mm512_dpbf16_ps(_mm512_setzero_ps(), (__m512bh)_mm512_load_si512(q + 1), y1);
            sum1 = _mm512_dpbf16_ps(sum1, (__m512bh)_mm512_load_si512(q + 2), y2);
            sum2 = _mm512_dpbf16_ps(sum2, (__m512bh)_mm512_load_si512(q + 3), y3);
            S[o * TOK + i] = _mm512_reduce_add_ps(_mm512_add_ps(sum1, sum2));
          }
        } else {
          for (int o = 0; o < nheads; o++) {
            __m512i a = _mm512_add_epi32(_mm512_load_si512(k + 0), _mm512_load_si512(k + 64));
            __m512i c = _mm512_add_epi32(_mm512_load_si512(k + 128), _mm512_load_si512(k + 192));
            S[o * TOK + i] = (float)(_mm512_reduce_add_epi32(_mm512_add_epi32(a, c)) & 0xffff);
          }
        }
      }
      uint64_t t2 = __rdtsc();
      uint64_t d = t2 - t1;
      t1 = t2;
      r.k += d;
      r.bpos[b] += d;
      r.nblk++;
      r.slow15 += d >= thr15;
      r.slow20 += d >= thr20;
      if (w->samples && w->nsamples < w->cap) w->samples[w->nsamples++] = (uint32_t)d;
    }
    if (feat & F_EXP) {
      softmax_v(w, S, W, scr, V, was_valid, feat);
      uint64_t t3 = __rdtsc();
      r.smv += t3 - t1;
      r.check += w->sstar[0] + w->sstar[HEADS - 1];
    } else {
      r.check += S[0] + S[(nheads - 1) * TOK + TOK - 1];
    }
  }
  r.wall = __rdtsc() - tstart;
  w->r = r;
}

static int cmp_u32(const void *a, const void *b) {
  uint32_t x = *(const uint32_t *)a, y = *(const uint32_t *)b;
  return (x > y) - (x < y);
}

static size_t g_region_bytes;
static char *g_region;

static void *worker(void *arg) {
  worker_t *w = arg;
  if (w->cpu >= 0) {
    cpu_set_t cs;
    CPU_ZERO(&cs);
    CPU_SET(w->cpu, &cs);
    if (pthread_setaffinity_np(pthread_self(), sizeof cs, &cs) != 0) {
      fprintf(stderr, "kvhello: cannot pin thread %d to CPU %d\n", w->id, w->cpu);
      exit(2);
    }
  }
  char stack_pool[POOL] __attribute__((aligned(64)));
  char *pool = g_place == 0 ? tls_pool : g_place == 1 ? stack_pool : w->heap_pool;
  memset(pool, 0, POOL);
  /* First touch on the CPU of this thread: fill the K and V rows. */
  uint64_t seed = g_seed + 0x1234567ull * (uint64_t)(w->id + 1);
  uint16_t *p = (uint16_t *)w->kv;
  for (size_t i = 0; i < g_blocks * KVBYTES / 2; i++) p[i] = rnd_bf16(&seed);
  uint16_t *qs = (uint16_t *)w->qsrc;
  for (int i = 0; i < HEADS * 128; i++) qs[i] = rnd_bf16(&seed);
  for (int i = 0; i < HEADS * 128; i++) w->vstar[i] = 0;
  atomic_fetch_add(&g_ready, 1);
  int seen = 0;
  for (;;) {
    int e;
    while ((e = atomic_load_explicit(&g_epoch, memory_order_acquire)) == seen) {
      if (g_spin) _mm_pause();
      else usleep(50);
    }
    seen = e;
    int cur = atomic_load(&g_cur);
    if (cur == -1) break;
    if (cur == -2) { /* warm-up: find the usual block time of this thread */
      w->thr15 = w->thr20 = UINT64_MAX;
      w->cap = g_batch * (TOK / BLK);
      if (!w->samples) w->samples = malloc(w->cap * sizeof(uint32_t));
      run_batch(w, pool, &g_set[0], g_batch);
      qsort(w->samples, w->nsamples, sizeof(uint32_t), cmp_u32);
      uint64_t med = w->samples[w->nsamples / 2];
      w->thr15 = med * 3 / 2;
      w->thr20 = med * 2;
      if (!g_dump) {
        free(w->samples);
        w->samples = NULL;
      }
    } else {
      run_batch(w, pool, &g_set[cur], g_batch);
    }
    atomic_fetch_add(&g_done, 1);
  }
  return NULL;
}

static void run_epoch(int cur) {
  atomic_store(&g_done, 0);
  atomic_store(&g_cur, cur);
  atomic_fetch_add_explicit(&g_epoch, 1, memory_order_release);
  while (atomic_load(&g_done) < g_threads) usleep(100);
}

static double measure_tsc_hz(void) {
  struct timespec a, b;
  clock_gettime(CLOCK_MONOTONIC_RAW, &a);
  uint64_t t0 = __rdtsc();
  usleep(200000);
  uint64_t t1 = __rdtsc();
  clock_gettime(CLOCK_MONOTONIC_RAW, &b);
  double s = (double)(b.tv_sec - a.tv_sec) + (double)(b.tv_nsec - a.tv_nsec) * 1e-9;
  return (double)(t1 - t0) / s;
}

static char *alloc_region(size_t bytes) {
  const size_t two_mb = 2u << 20, one_gb = 1u << 30;
  char *p;
  if (g_pages == 0 || g_pages == 1) { /* 4 KiB pages, or transparent huge pages */
    char *raw = mmap(NULL, bytes + two_mb, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (raw == MAP_FAILED) die("mmap");
    p = (char *)(((uintptr_t)raw + two_mb - 1) & ~(uintptr_t)(two_mb - 1));
    if (madvise(p, bytes, g_pages == 1 ? MADV_HUGEPAGE : MADV_NOHUGEPAGE) != 0) die("madvise");
  } else if (g_pages == 2) { /* a file in a hugetlbfs mount, as tron uses */
    char path[512];
    snprintf(path, sizeof path, "%s.%d", g_hpath, (int)getpid());
    int fd = open(path, O_CREAT | O_EXCL | O_RDWR, 0600);
    if (fd < 0) die("open of the huge page file");
    unlink(path); /* the pages go back to the pool when the program ends */
    size_t len = (bytes + one_gb - 1) & ~(size_t)(one_gb - 1);
    if (ftruncate(fd, (off_t)len) != 0) die("ftruncate of the huge page file");
    p = mmap(NULL, len, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    if (p == MAP_FAILED) die("mmap of the huge page file");
    close(fd);
  } else { /* anonymous huge pages of 2 MiB (3) or 1 GiB (4) from the pool */
    int shift = g_pages == 3 ? 21 : 30;
    size_t hp = (size_t)1 << shift;
    size_t len = (bytes + hp - 1) & ~(hp - 1);
    p = mmap(NULL, len, PROT_READ | PROT_WRITE,
        MAP_PRIVATE | MAP_ANONYMOUS | MAP_HUGETLB | (shift << MAP_HUGE_SHIFT), -1, 0);
    if (p == MAP_FAILED) die("mmap with MAP_HUGETLB");
  }
  return p;
}

/* Print the page size lines of the mapping that holds 'addr'. */
static void print_smaps(const char *addr) {
  FILE *f = fopen("/proc/self/smaps", "r");
  if (!f) return;
  char line[512];
  int in = 0;
  while (fgets(line, sizeof line, f)) {
    unsigned long lo, hi;
    if (sscanf(line, "%lx-%lx ", &lo, &hi) == 2 && strchr(line, '-') && line[0] != ' ' &&
        strstr(line, "kB") == NULL) {
      in = ((uintptr_t)addr >= lo && (uintptr_t)addr < hi);
      if (in) printf("# map %s", line);
      continue;
    }
    if (in && (!strncmp(line, "KernelPageSize", 14) || !strncmp(line, "AnonHugePages", 13) ||
                  !strncmp(line, "Rss", 3) || !strncmp(line, "Size", 4) ||
                  !strncmp(line, "Shared_Hugetlb", 14) || !strncmp(line, "Private_Hugetlb", 15)))
      printf("# map   %s", line);
  }
  fclose(f);
}

static void parse_cpus(const char *s) {
  while (*s) {
    char *end;
    long a = strtol(s, &end, 10), b = a;
    if (*end == '-') b = strtol(end + 1, &end, 10);
    for (long c = a; c <= b && g_ncpus < 1024; c++) g_cpus[g_ncpus++] = (int)c;
    s = (*end == ',') ? end + 1 : end;
    if (*end != ',' && *end != 0) break;
  }
}

static void add_setting(const char *s) {
  int a = 0, b = -1, c = -1;
  int n = sscanf(s, "%d:%d:%d", &a, &b, &c);
  if (n < 1 || g_nset >= 512) {
    fprintf(stderr, "kvhello: bad setting '%s'\n", s);
    exit(2);
  }
  if (b < 0) b = a;
  if (c < 0) c = a;
  if ((a | b | c) & 63 || a >= PAGE || b >= PAGE || c >= PAGE) {
    fprintf(stderr, "kvhello: offsets must be multiples of 64 below 4096: '%s'\n", s);
    exit(2);
  }
  g_set[g_nset++] = (struct setting){a, b, c};
}

static void usage(void) {
  fprintf(stderr,
      "usage: kvhello [options]\n"
      "  -L n        level 0..3 (default 3), see the head of kvhello.c\n"
      "  -f mask     feature mask in place of the level preset\n"
      "  -s S[:Q[:W]]  one setting: offsets of S, Q, W modulo 4096 (repeat; Q and W default to S)\n"
      "  -S step     settings 0, step, 2*step ... below 4096 for S = Q = W\n"
      "  -x          the exp results go to the separate array W\n"
      "  -p place    tls (default), stack, heap\n"
      "  -t n        threads (default 1)\n"
      "  -c list     CPUs for the threads, e.g. 4-11,20 (default: not pinned)\n"
      "  -b n        kv blocks per thread, 32 KiB each (default 4096 = 128 MiB)\n"
      "  -d n        distance in kv blocks from one visit to the next (default 1)\n"
      "  -n n        visits per batch (default 512)\n"
      "  -r n        repetitions of the whole setting list (default 20)\n"
      "  -j n        visits per call: the first visit of a call starts a new result (default 8)\n"
      "  -P n        software prefetch of the K row n rows ahead (default 0 = none)\n"
      "  -m kind     memory of the kv blocks: 4k (default), thp, file:<path in hugetlbfs>, h2m, h1g\n"
      "  -k bytes    shift of the kv blocks inside their memory page (multiple of 64, default 0)\n"
      "  -q bytes    offset of the scratch row modulo 4096 (default 1024)\n"
      "  -w n        warm-up batches (default 2)\n"
      "  -z          threads sleep between batches instead of spinning\n"
      "  -D file     write the ticks of every block of every batch to a binary file\n");
  exit(2);
}

int main(int argc, char **argv) {
  int opt, step = 0;
  while ((opt = getopt(argc, argv, "L:f:s:S:xp:t:c:b:d:n:r:j:P:m:k:q:w:zD:h")) != -1) {
    switch (opt) {
      case 'L': g_level = atoi(optarg); break;
      case 'f': g_feat = (int)strtol(optarg, NULL, 0); break;
      case 's': add_setting(optarg); break;
      case 'S': step = atoi(optarg); break;
      case 'x': g_expsep = 1; break;
      case 'p':
        g_place = !strcmp(optarg, "tls") ? 0 : !strcmp(optarg, "stack") ? 1 : !strcmp(optarg, "heap") ? 2 : -1;
        if (g_place < 0) usage();
        break;
      case 't': g_threads = atoi(optarg); break;
      case 'c': parse_cpus(optarg); break;
      case 'b': g_blocks = strtoull(optarg, NULL, 0); break;
      case 'd': g_stride = strtoull(optarg, NULL, 0); break;
      case 'n': g_batch = strtoull(optarg, NULL, 0); break;
      case 'r': g_reps = strtoull(optarg, NULL, 0); break;
      case 'j': g_calls = strtoull(optarg, NULL, 0); break;
      case 'P': g_prefetch = atoi(optarg); break;
      case 'm':
        if (!strcmp(optarg, "4k")) g_pages = 0;
        else if (!strcmp(optarg, "thp")) g_pages = 1;
        else if (!strncmp(optarg, "file:", 5)) { g_pages = 2; g_hpath = optarg + 5; }
        else if (!strcmp(optarg, "h2m")) g_pages = 3;
        else if (!strcmp(optarg, "h1g")) g_pages = 4;
        else usage();
        break;
      case 'k': g_kvoff = strtoull(optarg, NULL, 0); break;
      case 'q': g_scr_off = atoi(optarg); break;
      case 'w': g_warm = strtoull(optarg, NULL, 0); break;
      case 'z': g_spin = 0; break;
      case 'D': g_dump = optarg; break;
      default: usage();
    }
  }
  if (step > 0)
    for (int o = 0; o < PAGE; o += step) {
      char buf[32];
      snprintf(buf, sizeof buf, "%d", o);
      add_setting(buf);
    }
  if (g_nset == 0) {
    add_setting("512");
    add_setting("2304");
  }
  if (g_feat < 0) {
    static const int preset[4] = {0, F_STORE16, F_STORE16 | F_DOT | F_INIT | F_MKQ,
        F_STORE16 | F_DOT | F_INIT | F_MKQ | F_EXP | F_V | F_VSTAR};
    if (g_level < 0 || g_level > 3) usage();
    g_feat = preset[g_level];
  }
  if (g_threads < 1 || g_blocks < 1 || g_calls < 1 || g_batch < 1 || (g_kvoff & 63) || g_kvoff >= PAGE ||
      (g_scr_off & 63) || g_stride < 1 || g_stride >= g_blocks + (g_blocks == 1))
    usage();
  if (g_ncpus && g_ncpus < g_threads) {
    fprintf(stderr, "kvhello: %d threads need %d CPUs in -c\n", g_threads, g_threads);
    return 2;
  }

  g_tsc_hz = measure_tsc_hz();
  const size_t per_thread = g_blocks * KVBYTES;
  g_region_bytes = per_thread * (size_t)g_threads + PAGE;
  g_region = alloc_region(g_region_bytes);
  g_w = calloc((size_t)g_threads, sizeof(worker_t));
  for (int i = 0; i < g_threads; i++) {
    worker_t *w = &g_w[i];
    w->id = i;
    w->cpu = g_ncpus ? g_cpus[i] : -1;
    w->kv = g_region + g_kvoff + per_thread * (size_t)i;
    if (posix_memalign((void **)&w->qsrc, 64, HEADS * ROW) || posix_memalign((void **)&w->vstar, 64, HEADS * 128 * 4) ||
        posix_memalign((void **)&w->heap_pool, PAGE, POOL))
      die("posix_memalign");
  }

  printf("# kvhello level=%d feat=0x%x threads=%d place=%s expsep=%d prefetch=%d blocks=%zu stride=%zu batch=%zu "
         "reps=%zu calls=%zu pages=%d kvoff=%zu scr_off=%d spin=%d\n",
      g_level, g_feat, g_threads, g_place == 0 ? "tls" : g_place == 1 ? "stack" : "heap", g_expsep, g_prefetch,
      g_blocks, g_stride, g_batch, g_reps, g_calls, g_pages, g_kvoff, g_scr_off, g_spin);
  printf("# tsc_hz=%.0f kv_bytes_per_thread=%zu\n", g_tsc_hz, per_thread);

  for (int i = 0; i < g_threads; i++)
    if (pthread_create(&g_w[i].th, NULL, worker, &g_w[i]) != 0) die("pthread_create");
  while (atomic_load(&g_ready) < g_threads) usleep(1000);
  print_smaps(g_w[0].kv);

  for (size_t i = 0; i < g_warm; i++) run_epoch(-2);
  for (int i = 0; i < g_threads; i++)
    printf("# thread %d cpu %d usual_block_ticks=%lu (%.1f ns) kv_page_offset=%lu pool=%p\n", i, g_w[i].cpu,
        (unsigned long)(g_w[i].thr20 / 2), (double)(g_w[i].thr20 / 2) / g_tsc_hz * 1e9,
        (unsigned long)((uintptr_t)g_w[i].kv & (PAGE - 1)), (void *)g_w[i].addr_pool);

  FILE *dump = NULL;
  if (g_dump) {
    dump = fopen(g_dump, "wb");
    if (!dump) die("open of the dump file");
  }
  printf("#cols rep set s_off q_off w_off thread cpu visits pre_ticks k_ticks smv_ticks wall_ticks nblk slow15 slow20 "
         "b0 b1 b2 b3 check s_addr_off q_addr_off w_addr_off\n");
  for (size_t rep = 0; rep < g_reps; rep++) {
    for (int k = 0; k < g_nset; k++) {
      int cur = (int)((k + rep) % (size_t)g_nset); /* rotate the order of the settings */
      run_epoch(cur);
      for (int i = 0; i < g_threads; i++) {
        worker_t *w = &g_w[i];
        const struct result *r = &w->r;
        printf("R %zu %d %d %d %d %d %d %zu %lu %lu %lu %lu %lu %lu %lu %lu %lu %lu %lu %.6g %lu %lu %lu\n", rep, cur,
            g_set[cur].s, g_set[cur].q, g_set[cur].w, i, w->cpu, g_batch, (unsigned long)r->pre,
            (unsigned long)r->k, (unsigned long)r->smv, (unsigned long)r->wall, (unsigned long)r->nblk,
            (unsigned long)r->slow15, (unsigned long)r->slow20, (unsigned long)r->bpos[0],
            (unsigned long)r->bpos[1], (unsigned long)r->bpos[2], (unsigned long)r->bpos[3], r->check,
            (unsigned long)(w->addr_s & (PAGE - 1)), (unsigned long)(w->addr_q & (PAGE - 1)),
            (unsigned long)(w->addr_w & (PAGE - 1)));
        if (dump && w->samples) {
          uint32_t hdr[4] = {(uint32_t)rep, (uint32_t)cur, (uint32_t)i, (uint32_t)w->nsamples};
          fwrite(hdr, sizeof hdr, 1, dump);
          fwrite(w->samples, sizeof(uint32_t), w->nsamples, dump);
        }
      }
    }
    fflush(stdout);
  }
  atomic_store(&g_cur, -1); /* stop */
  atomic_fetch_add_explicit(&g_epoch, 1, memory_order_release);
  for (int i = 0; i < g_threads; i++) pthread_join(g_w[i].th, NULL);
  if (dump) fclose(dump);
  return 0;
}
