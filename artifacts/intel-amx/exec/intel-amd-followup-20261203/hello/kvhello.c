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
 *   -L 4  exact d    level 3 with the softmax and V part in tron's exact form:
 *                    the same memory accesses in the same order (stepd_exact),
 *                    the scalar values of the kernel in a "slot block" that
 *                    lies 1,472 bytes below S as in tron's stack frame, one
 *                    call of expf and one lookup call per head
 *   -L 5  checks     level 4 plus the per-row code of tron's row loop (2 reads
 *                    of records, 3 reads and 2 writes of slots per row, one
 *                    lookup call per visit), the query build through a called
 *                    function, and the dot products with their loads in
 *                    tron's order
 *   -L 6  jobs       level 5 in job mode: all threads start a job together,
 *                    each runs its visits, then each polls a shared counter
 *                    until all are done (tron: run_attention_job), and waits
 *                    for the next job as tron's pool threads do (MONITORX and
 *                    MWAITX on AMD)
 *
 * Levels 0 to 3 use the code of the first version (run_batch, softmax_v).
 * Levels 4 to 6, job mode, -p frame and -d 0 use run_x_body.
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
#include <cpuid.h>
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
  POOL = 5 * WIN        /* windows for S, Q, W, the scratch row and the slot block */
};

enum {                  /* features, set by the level or by -f */
  F_STORE16 = 1,        /* 16 results per row instead of 1 */
  F_DOT = 2,            /* bf16 dot products against Q instead of plain sums */
  F_INIT = 4,           /* fill S with -inf at the start of a visit */
  F_MKQ = 8,            /* build Q again at the start of a visit */
  F_EXP = 16,           /* softmax step: scale, max, exp */
  F_V = 32,             /* weighted sums over the V rows */
  F_VSTAR = 64,         /* update of the per-head result */
  F_EXACT = 128,        /* softmax and V part in tron's exact form */
  F_CHECKS = 256,       /* per-row code of tron's row loop, lookup calls, query build by a call */
  F_ROWX = 512          /* dot products with their loads in tron's order */
};

/* The slot block: the scalar values that tron's kernel function keeps on its
 * stack. The numbers are the offsets from the stack pointer in tron build M
 * (main at da12ea94c2). S (tron: s_pages) starts at 0x5c0 and Q (tron: dot_q)
 * at 0x25c0, so every slot lies 704 to 1,448 bytes below S. Some slots hold
 * one value in the row loop and another value in the softmax part. */
enum {
  SL_FLAG14 = 0x14,   /* byte: read once per visit */
  SL_RANGE = 0x18,    /* pointer to the range record */
  SL_QPOS = 0x20,     /* row loop: position of the query token, read per row; softmax part: head index */
  SL_PAGE = 0x28,     /* pointer to the page record */
  SL_WIN = 0x34,      /* 4 bytes: attention window */
  SL_T40 = 0x40,
  SL_NREL = 0x48,     /* count of used rows: read, plus 1, written per row */
  SL_STO = 0x58,      /* storage offset of the page (here: the number of the kv block) */
  SL_T60 = 0x60,
  SL_MSTARS = 0x68,   /* pointer to the per-head maxima */
  SL_CORR = 0x70,     /* row loop: mask word; softmax part: 16 bytes, the correction factor */
  SL_KPOS = 0x80,     /* row loop: position of the first row, read per row; softmax part: 16 bytes, the maximum */
  SL_MWORD = 0xa0,    /* index of the mask word */
  SL_VALID = 0xb0,    /* byte: the per-head results hold earlier visits */
  SL_SCRATCH = 0xd0,  /* pointer to the result area of this thread */
  SL_VSTARS = 0xe0,   /* pointer to the per-head V sums */
  SL_KVHEAD = 0xf0,
  SL_T0F8 = 0xf8,
  SL_OUT = 0x100,     /* 3 x 8 bytes: result of the K lookup; then the row index, written per row */
  SL_SSTARS = 0x178,  /* pointer to the per-head sums */
  SL_QSRC = 0x1b8,    /* pointer to the query vectors */
  SL_T1C0 = 0x1c0,
  SL_T1C8 = 0x1c8,
  SL_T200 = 0x200,
  SL_T240 = 0x240,
  SL_SCALE = 0x2c0,   /* 64 bytes: the scale vector */
  SL_S = 0x5c0,
  SL_Q = 0x25c0
};

enum { W_AUTO, W_MWAITX, W_TSX, W_PAUSE, W_SPIN };
static const char *const g_wait_name[] = {"auto", "mwaitx", "tsx", "pause", "spin"};

/* One page in front of the windows: room for the slot block below S. */
static __thread char tls_pool[PAGE + POOL] __attribute__((aligned(64)));

struct setting {
  int s, q, w; /* wanted offsets modulo 4,096 of S, Q and W */
};

static int g_level = 3, g_feat = -1, g_threads = 1, g_place = 0, g_expsep = 0;
static int g_prefetch = 0, g_scr_off = 1024, g_pages = 0, g_spin = 1;
static size_t g_blocks = 4096, g_stride = 1, g_batch = 512, g_reps = 20, g_calls = 8;
static size_t g_kvoff = 0, g_warm = 2;
static int g_job = -1;        /* job mode; -1 = by the level */
static int g_jsec = 2;        /* sections per job (tron: one per KV head) */
static int g_uneven = 0;      /* one more visit in a job when (thread + job) % g_uneven == 0 */
static int g_fold = 0;        /* after a job, the first thread of every group of g_fold reads the results of the others */
static int g_wait = W_AUTO, g_wait_used = W_PAUSE;
static int g_slot_off = -1;   /* offset of the slot block modulo 4,096; -1 = 1,472 bytes below S */
static int g_calls_set = 0, g_newpath = 0;
static const char *g_gap_arg = NULL;
static uint64_t g_gap = 0;    /* idle time before a job, in ticks */
static uint64_t g_cyc_10us = 0, g_cyc_mwait_min = 0;
static const char *g_hpath = NULL, *g_dump = NULL;
static struct setting g_set[512];
static int g_nset = 0;
static int g_cpus[1024], g_ncpus = 0;
static double g_tsc_hz = 0;

struct result {
  uint64_t pre, k, smv, wall, nblk, slow15, slow20, bpos[4];
  double check;
};

struct jres { /* job mode: sums over the jobs of one batch */
  uint64_t jobs, nfirst, nlater, first, later, wait, busy, join, fold;
  uint64_t fpre, fk, fsmv, fb[4];          /* parts of the first visits */
  uint64_t layer, layer_max, sect, cycle;  /* thread 0 only */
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
  /* levels 4 to 6 */
  char *scratch;      /* result area: V sums, then the sums, then the maxima */
  uint16_t *vstar16;  /* per-head V sums: 32 heads x 128 bf16 values (tron: v_stars) */
  float *sstars, *mstars; /* 32 heads each (tron: s_stars, m_stars) */
  char *rec;          /* records that the kernel reads: book, pages, ranges, table */
  char *book, *page, *range;
  uint64_t walk;      /* state of the random walk */
  uint64_t jseen;     /* last job number seen */
  size_t nvis;        /* visits done in the batch */
  struct jres j;
  uintptr_t frame_s;  /* -p frame: address of S in the last call */
  long frame_gap;     /* -p frame: bytes from the stack pointer to the frame block */
  double foldsum;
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
static inline __attribute__((always_inline)) void softmax_v(worker_t *w, float *S, float *W, float *scr, const char *V,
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

/* noinline and always_inline keep the machine code of levels 0 to 3 as it
 * was in the first version (binary 5bf0fd1d0a6611bd). */
static __attribute__((noinline)) void run_batch(worker_t *w, char *pool, const struct setting *st, size_t visits) {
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

/* ------------------------------------------------------------------------
 * Levels 4 to 6: the parts of tron's kernel that the first version lacks.
 * ------------------------------------------------------------------------ */

#define SL64(o) (*(volatile uint64_t *)(slot + (o)))
#define SL32(o) (*(volatile uint32_t *)(slot + (o)))
#define SL8(o) (*(volatile uint8_t *)(slot + (o)))
/* The compiler must keep the memory accesses before and after this line in
 * their order. The line makes no instruction. */
#define ORDER() __asm__ volatile("" ::: "memory")

/* Lines that the threads share in job mode. Every line has 64 bytes. */
static struct { _Alignas(64) _Atomic uint64_t v; char pad[56]; } g_jstart, g_jarr, g_jdone, g_never;
/* tron: plan_state.sections_left, one counter per KV head, both in one line */
static struct { _Alignas(64) _Atomic int64_t left[2]; char pad[48]; } g_jleft;

static __attribute__((noinline, cold, noreturn)) void bad_path(int code) {
  fprintf(stderr, "kvhello: a check of the tron-like code failed (%d)\n", code);
  exit(3);
}

/* tron's exp (5th order, clamp below -87.3, result 0 there) */
static inline __attribute__((always_inline)) __m512 exp512t(__m512 x) {
  const __m512 half = _mm512_set1_ps(0.5f);
  const __m512 n = _mm512_roundscale_ps(_mm512_fmadd_ps(_mm512_set1_ps(1.44269504f), x, half), 0x01);
  const __mmask16 keep = _mm512_cmp_ps_mask(x, _mm512_set1_ps(-87.3f), _CMP_NLT_US);
  __m512 r = _mm512_fmadd_ps(n, _mm512_set1_ps(-0.693147181f), x);
  const __m512 r2 = _mm512_mul_ps(r, r);
  __m512 p = _mm512_fmadd_ps(_mm512_set1_ps(1.98412698e-4f), r, _mm512_set1_ps(1.38888889e-3f));
  __m512 q = _mm512_fmadd_ps(_mm512_set1_ps(8.33333333e-3f), r, _mm512_set1_ps(4.16666667e-2f));
  q = _mm512_fmadd_ps(r2, p, q);
  __m512 t = _mm512_fmadd_ps(_mm512_set1_ps(1.66666667e-1f), r, half);
  t = _mm512_fmadd_ps(r2, q, t);
  r = _mm512_add_ps(r, _mm512_set1_ps(1.0f));
  r = _mm512_fmadd_ps(r2, t, r);
  return _mm512_maskz_scalef_ps(keep, r, n);
}

/* tron: book::slot_page. It turns the storage offset of a page into the
 * place of its kv block: 3 words written through 'out'. */
static __attribute__((noinline)) void slot_page(volatile uint64_t *out, const char *book, uint64_t sto) {
  volatile uint64_t keep = sto; /* one write and one read in the frame of this function */
  const uint64_t base = *(const volatile uint64_t *)(book + 0x98);
  const uint64_t stride = *(const volatile uint64_t *)(book + 0xa0);
  const volatile uint64_t *tab = (const volatile uint64_t *)(uintptr_t) * (const volatile uint64_t *)(book + 0xa8);
  const uint64_t e = tab[sto & 63] + (keep & ~(uint64_t)63);
  out[0] = base;
  out[1] = stride;
  out[2] = e;
}

/* tron: the query build is a called function. 'closure' holds 4 pointers to
 * values in the frame of the caller. Per head: 4 loads, then 4 stores. */
static __attribute__((noinline)) void build_q(__m512i *Q, const char *closure) {
  const char *pq = (const char *)(uintptr_t) * (const volatile uint64_t *)(closure + 0);
  const char *pk = (const char *)(uintptr_t) * (const volatile uint64_t *)(closure + 8);
  const __m512i *src = (const __m512i *)(uintptr_t) * (const volatile uint64_t *)pq;
  src += *(const volatile uint64_t *)pk * (HEADS * 4);
  for (int o = 0; o < HEADS; o++) {
    const __m512i a = _mm512_load_si512(src + o * 4 + 0), b = _mm512_load_si512(src + o * 4 + 1);
    const __m512i c = _mm512_load_si512(src + o * 4 + 2), d = _mm512_load_si512(src + o * 4 + 3);
    ORDER();
    _mm512_store_si512(Q + o * 4 + 0, a);
    _mm512_store_si512(Q + o * 4 + 1, b);
    _mm512_store_si512(Q + o * 4 + 2, c);
    _mm512_store_si512(Q + o * 4 + 3, d);
    ORDER();
  }
}

/* Values that stay the same for all visits of a batch. */
static inline void slots_init(worker_t *w, char *slot) {
  SL8(SL_FLAG14) = 0;
  SL64(SL_RANGE) = (uint64_t)(uintptr_t)w->range;
  SL32(SL_WIN) = 1u << 30;
  SL64(SL_MSTARS) = (uint64_t)(uintptr_t)w->mstars;
  SL64(SL_MWORD) = 0;
  SL64(SL_SCRATCH) = (uint64_t)(uintptr_t)w->scratch;
  SL64(SL_VSTARS) = (uint64_t)(uintptr_t)w->vstar16;
  SL64(SL_SSTARS) = (uint64_t)(uintptr_t)w->sstars;
  SL64(SL_QSRC) = (uint64_t)(uintptr_t)w->qsrc;
  SL64(SL_T1C0) = 0;
  SL64(SL_T1C8) = 0;
  SL64(SL_KVHEAD) = 0;
  SL64(SL_PAGE) = (uint64_t)(uintptr_t)w->page;
}

/* The softmax step and the V sums in tron's form (build M, both branches of
 * was_valid). Per head, in this order:
 *   read of the KV head slot; load of the scale vector from its slot;
 *   4 x (load of one line of the row, multiply, store of the line);
 *   maximum; read of the was_valid slot; write of the head index slot;
 *   read of the earlier maximum; 4 x (exp of one line, store of the line);
 *   write of the maximum slot; call of expf; reads of the page record and
 *   the book record; writes of 3 slots and of the first 8 bytes of Q; write
 *   of the correction slot; call of the lookup, which writes 24 bytes of Q;
 *   reads of these 24 bytes and of 4 slots;
 *   per pair of V rows: 2 loads of 4 bytes from the row, 4 loads of V lines,
 *   4 VDPBF16PS, then 4 x (load of a V line, VDPBF16PS);
 *   8 x (load of 32 bytes of the V sums, convert, multiply-add, convert,
 *   store of 32 bytes); 4 loads of the row for its sum; update of the sum
 *   and of the maximum of the head.
 * 'S' holds the scores. 'W' receives the scaled scores and the exp results
 * (W == S in tron main; another array in the probe build with
 * TRON_PROBE_EXP_SEPARATE). The V lookup writes its result into Q, as tron
 * does: the compiler gave this value the place of dot_q. */
static inline __attribute__((always_inline)) void stepd_exact(char *slot, float *S, float *W, __m512i *Q, int feat) {
  const __m512 ninf = _mm512_set1_ps(-INFINITY);
  const __m512i hi16 = _mm512_set1_epi32((int)0xffff0000);
  for (uint64_t h = 0; h < HEADS; h++) {
    const uint64_t kvh = SL64(SL_KVHEAD);
    const uint64_t rb = kvh * HEADS + h;
    const float *s = S + h * TOK;
    float *o = W + h * TOK;
    const __m512 sc = *(volatile __m512 *)(slot + SL_SCALE);
    const __m512 x0 = _mm512_mul_ps(sc, _mm512_load_ps(s + 0));
    _mm512_store_ps(o + 0, x0);
    ORDER();
    const __m512 x1 = _mm512_mul_ps(sc, _mm512_load_ps(s + 16));
    _mm512_store_ps(o + 16, x1);
    ORDER();
    const __m512 x2 = _mm512_mul_ps(sc, _mm512_load_ps(s + 32));
    _mm512_store_ps(o + 32, x2);
    ORDER();
    const __m512 x3 = _mm512_mul_ps(sc, _mm512_load_ps(s + 48));
    _mm512_store_ps(o + 48, x3);
    ORDER();
    float m = _mm512_reduce_max_ps(
        _mm512_max_ps(_mm512_max_ps(x2, _mm512_max_ps(x0, ninf)), _mm512_max_ps(x3, _mm512_max_ps(x1, ninf))));
    const int valid = SL8(SL_VALID) != 0;
    SL64(SL_QPOS) = h;
    float mprev = 0, corr = 1;
    if (valid) {
      SL64(SL_T60) = (uint64_t)(uintptr_t)s;
      mprev = ((const float *)(uintptr_t)SL64(SL_MSTARS))[rb];
      if (mprev > m) m = mprev;
    }
    const __m512 mm = _mm512_set1_ps(m);
    _mm512_store_ps(o + 0, exp512t(_mm512_sub_ps(x0, mm)));
    ORDER();
    _mm512_store_ps(o + 16, exp512t(_mm512_sub_ps(x1, mm)));
    ORDER();
    _mm512_store_ps(o + 32, exp512t(_mm512_sub_ps(x2, mm)));
    ORDER();
    _mm512_store_ps(o + 48, exp512t(_mm512_sub_ps(x3, mm)));
    ORDER();
    *(volatile __m128 *)(slot + SL_KPOS) = _mm_set_ss(m);
    if (valid) corr = expf(mprev - m);
    __m512 t0 = _mm512_setzero_ps(), t1 = t0, t2 = t0, t3 = t0, t4 = t0, t5 = t0, t6 = t0, t7 = t0;
    if (feat & F_V) {
      const char *page = (const char *)(uintptr_t)SL64(SL_PAGE);
      const char *book = (const char *)(uintptr_t) * (const volatile uint64_t *)page;
      const uint64_t idx = (uint64_t)(page - (const char *)(uintptr_t) * (const volatile uint64_t *)(book + 0x70)) >> 6;
      const uint64_t sto = SL64(SL_STO);
      SL64(SL_T200) = sto;
      SL64(SL_T240) = kvh;
      SL64(SL_T40) = idx;
      if (*(const volatile uint64_t *)(book + 0xb8) != 0) bad_path(1);
      if (*(const volatile uint64_t *)book <= idx) bad_path(2);
      if (kvh >= 2) bad_path(3);
      volatile uint64_t *out = (volatile uint64_t *)Q;
      out[0] = sto;
      const uint64_t hi = *(const volatile uint64_t *)(book + 0x88), lo = *(const volatile uint64_t *)(book + 0x90);
      const uint64_t skew = *(const volatile uint8_t *)(book + 0x50);
      if (sto < lo || sto >= hi - skew + lo) bad_path(4);
      const uint64_t alt = *(const volatile uint64_t *)(book + 0x48);
      if (valid) *(volatile __m128 *)(slot + SL_CORR) = _mm_set_ss(corr);
      else SL64(SL_CORR) = (uint64_t)(uintptr_t)o;
      slot_page(out, book, alt ? alt : sto - lo);
      const char *base = (const char *)(uintptr_t)out[0];
      if (!base) bad_path(5);
      const char *page2 = (const char *)(uintptr_t)SL64(SL_PAGE);
      const uint64_t ntok = ((uint64_t) * (const volatile uint32_t *)(page2 + 0xc) + 1) & 0x1fffffffeull;
      const uint64_t o2 = out[2];
      const char *V = base + ((kvh * out[1] + o2) << 15) + KBYTES;
      if (valid) (void)SL64(SL_T60);
      for (uint64_t i = 0; i < ntok; i += 2) {
        const __m512i lo16 = _mm512_broadcastd_epi32(_mm_srli_epi32(_mm_castps_si128(_mm_load_ss(o + i)), 16));
        ORDER();
        const __m512bh w2 =
            (__m512bh)_mm512_ternarylogic_epi32(lo16, hi16, _mm512_castps_si512(_mm512_set1_ps(o[i + 1])), 0xf8);
        ORDER();
        const char *tile = V + i * ROW;
        const __m512bh v0 = (__m512bh)_mm512_load_si512(tile + 0);
        ORDER();
        const __m512bh v1 = (__m512bh)_mm512_load_si512(tile + 64);
        ORDER();
        const __m512bh v2 = (__m512bh)_mm512_load_si512(tile + 128);
        ORDER();
        const __m512bh v3 = (__m512bh)_mm512_load_si512(tile + 192);
        ORDER();
        t0 = _mm512_dpbf16_ps(t0, v0, w2);
        t1 = _mm512_dpbf16_ps(t1, v1, w2);
        t2 = _mm512_dpbf16_ps(t2, v2, w2);
        t3 = _mm512_dpbf16_ps(t3, v3, w2);
        t4 = _mm512_dpbf16_ps(t4, (__m512bh)_mm512_load_si512(tile + 256), w2);
        ORDER();
        t5 = _mm512_dpbf16_ps(t5, (__m512bh)_mm512_load_si512(tile + 320), w2);
        ORDER();
        t6 = _mm512_dpbf16_ps(t6, (__m512bh)_mm512_load_si512(tile + 384), w2);
        ORDER();
        t7 = _mm512_dpbf16_ps(t7, (__m512bh)_mm512_load_si512(tile + 448), w2);
        ORDER();
      }
    }
    /* the values that tron reads back from its slots after the calls */
    const uint64_t h2 = SL64(SL_QPOS);
    const __m128 m16 = *(volatile __m128 *)(slot + SL_KPOS);
    const float *e;
    if (valid) {
      if (feat & F_V) corr = _mm_cvtss_f32(*(volatile __m128 *)(slot + SL_CORR));
      e = o;
    } else {
      e = (feat & F_V) ? (const float *)(uintptr_t)SL64(SL_CORR) : o;
    }
    if ((feat & F_V) && (feat & F_VSTAR)) {
      uint16_t *vs = (uint16_t *)(uintptr_t)SL64(SL_VSTARS) + rb * 128;
      if (valid) {
        const __m512 cc = _mm512_set1_ps(corr);
#define VUP(c, t) \
  do { \
    __m512 y = _mm512_castsi512_ps( \
        _mm512_slli_epi32(_mm512_cvtepu16_epi32(_mm256_load_si256((const __m256i *)(vs + 16 * (c)))), 16)); \
    y = _mm512_fmadd_ps(y, cc, (t)); \
    _mm256_store_si256((__m256i *)(vs + 16 * (c)), (__m256i)_mm512_cvtneps_pbh(y)); \
    ORDER(); \
  } while (0)
        VUP(0, t0);
        VUP(1, t1);
        VUP(2, t2);
        VUP(3, t3);
        VUP(4, t4);
        VUP(5, t5);
        VUP(6, t6);
        VUP(7, t7);
#undef VUP
      } else {
#define VST(c, t) \
  do { \
    _mm256_store_si256((__m256i *)(vs + 16 * (c)), (__m256i)_mm512_cvtneps_pbh(t)); \
    ORDER(); \
  } while (0)
        VST(0, t0);
        VST(1, t1);
        VST(2, t2);
        VST(3, t3);
        VST(4, t4);
        VST(5, t5);
        VST(6, t6);
        VST(7, t7);
#undef VST
      }
    }
    __m512 a = _mm512_add_ps(_mm512_setzero_ps(), _mm512_load_ps(e + 0));
    ORDER();
    __m512 b = _mm512_add_ps(_mm512_setzero_ps(), _mm512_load_ps(e + 16));
    ORDER();
    a = _mm512_add_ps(a, _mm512_load_ps(e + 32));
    ORDER();
    b = _mm512_add_ps(b, _mm512_load_ps(e + 48));
    ORDER();
    const float sum = _mm512_reduce_add_ps(_mm512_add_ps(b, a));
    float *ss = (float *)(uintptr_t)SL64(SL_SSTARS);
    ss[rb] = valid ? corr * ss[rb] + sum : sum;
    ((float *)(uintptr_t)SL64(SL_MSTARS))[rb] = _mm_cvtss_f32(m16);
    h = h2;
  }
}

struct vctx {
  worker_t *w;
  char *slot;
  float *S, *W, *scr;
  __m512i *Q;
  int feat, pf;
  uint64_t thr15, thr20;
};

static inline size_t next_block(worker_t *w) {
  const size_t b = w->pos;
  if (g_stride) {
    w->pos += g_stride;
    if (w->pos >= g_blocks) w->pos -= g_blocks;
  } else {
    w->pos = (size_t)(rnd(&w->walk) % g_blocks);
  }
  return b;
}

/* One visit: the prepare part, the row loop, the softmax and V part.
 * 'feat' and 'pf' are constants in visit_l4, visit_l5, visit_l4x and
 * visit_l4c, so that the row loop holds no tests of them. */
static inline __attribute__((always_inline)) void visit_x(const struct vctx *c, struct result *res, size_t blk, int kvh,
    int was_valid, const int feat, const int pf, char *slot, float *S, __m512i *Q, float *W) {
  worker_t *w = c->w;
  const int nheads = (feat & F_STORE16) ? HEADS : 1;
  struct result acc; /* sums of this visit, added to 'res' at the end */
  struct result *r = &acc;
  memset(&acc, 0, sizeof acc);
  const char *K = w->kv + blk * KVBYTES;
  const char *page = NULL, *range = NULL;
  uint32_t window = 0;
  uint64_t t0 = __rdtsc();
  if (feat & (F_EXACT | F_CHECKS)) { /* the values of one page in their slots */
    SL64(SL_QPOS) = 4096;
    SL64(SL_KPOS) = 0;
    SL64(SL_CORR) = ~(uint64_t)0;
    SL64(SL_STO) = blk;
    SL64(SL_KVHEAD) = (uint64_t)kvh;
    SL8(SL_VALID) = (uint8_t)was_valid;
    *(volatile __m512 *)(slot + SL_SCALE) = _mm512_set1_ps(0.08838834764f); /* 1 / sqrt(128) */
  }
  if (feat & F_INIT) {
    const __m512 ninf = _mm512_set1_ps(-INFINITY);
    for (int j = 0; j < HEADS * TOK; j += 16) _mm512_store_ps(S + j, ninf);
  }
  if (feat & F_MKQ) {
    if (feat & F_CHECKS) {
      SL64(SL_OUT) = (uint64_t)(uintptr_t)(slot + SL_QSRC);
      SL64(SL_OUT + 8) = (uint64_t)(uintptr_t)(slot + SL_KVHEAD);
      SL64(SL_OUT + 16) = (uint64_t)(uintptr_t)(slot + SL_T1C8);
      SL64(SL_OUT + 24) = (uint64_t)(uintptr_t)(slot + SL_T1C0);
      build_q(Q, slot + SL_OUT);
    } else {
      for (int j = 0; j < HEADS * 4; j++) _mm512_store_si512(Q + j, _mm512_load_si512(w->qsrc + j));
    }
  }
  if (feat & F_CHECKS) {
    SL64(SL_SSTARS) = SL64(SL_SCRATCH) + 0x4000;
    SL64(SL_NREL) = 0;
    range = (const char *)(uintptr_t)SL64(SL_RANGE);
    page = (const char *)(uintptr_t)SL64(SL_PAGE);
    window = SL32(SL_WIN);
  }
  uint64_t t1 = __rdtsc();
  r->pre += t1 - t0;
  uint64_t keys = 0; /* tron looks the K rows up at the first row that it uses */
  int in_range = 0;
  for (int b = 0; b < TOK / BLK; b++) {
    for (int i = b * BLK; i < (b + 1) * BLK; i++) {
      if (feat & F_CHECKS) {
        /* tron per row: 2 reads of records, 3 reads and 2 writes of slots */
        const uint64_t kpos = (uint64_t)i + *(const volatile uint32_t *)(page + 8);
        if (__builtin_expect(kpos >= *(const volatile uint64_t *)(range + 8), 0)) bad_path(10);
        if (!in_range) { /* once per visit: may the query token see this range? */
          const uint64_t mw = *(const volatile uint64_t *)(range + 0x80 + SL64(SL_MWORD) * 8);
          if (SL8(SL_FLAG14) != 0 || !(SL64(SL_CORR) & mw)) bad_path(11);
          in_range = 1;
        }
        const uint32_t kp = (uint32_t)SL64(SL_KPOS) + (uint32_t)i;
        if (__builtin_expect((int32_t)(SL32(SL_QPOS) - kp) >= (int32_t)window, 0)) bad_path(12);
        if (__builtin_expect(!keys, 0)) { /* once per visit: where are the K rows of this page? */
          const char *book = (const char *)(uintptr_t) * (const volatile uint64_t *)page;
          const uint64_t idx =
              (uint64_t)(page - (const char *)(uintptr_t) * (const volatile uint64_t *)(book + 0x70)) >> 6;
          const uint64_t kvh2 = SL64(SL_KVHEAD);
          SL64(SL_T240) = SL64(SL_STO);
          SL64(SL_T40) = kvh2;
          SL64(SL_T0F8) = idx;
          if (*(const volatile uint64_t *)(book + 0xb8) != 0) bad_path(13);
          if (*(const volatile uint64_t *)book <= idx) bad_path(14);
          if (kvh2 >= 2) bad_path(15);
          const uint64_t sto = SL64(SL_STO);
          SL64(SL_OUT) = sto;
          const uint64_t hi = *(const volatile uint64_t *)(book + 0x88), lo = *(const volatile uint64_t *)(book + 0x90);
          const uint64_t skew = *(const volatile uint8_t *)(book + 0x50);
          if (sto < lo || sto >= hi - skew + lo) bad_path(16);
          const uint64_t alt = *(const volatile uint64_t *)(book + 0x48);
          slot_page((volatile uint64_t *)(slot + SL_OUT), book, alt ? alt : sto - lo);
          const uint64_t base = SL64(SL_OUT);
          if (!base) bad_path(17);
          keys = base + ((kvh2 * SL64(SL_OUT + 8) + SL64(SL_OUT + 16)) << 15);
          SL64(SL_OUT) = (uint64_t)i;
          window = SL32(SL_WIN);
          page = (const char *)(uintptr_t)SL64(SL_PAGE);
          K = (const char *)(uintptr_t)keys;
        } else {
          SL64(SL_OUT) = (uint64_t)i;
        }
        SL64(SL_NREL) = (uint64_t)((uint32_t)SL64(SL_NREL) + 1);
      }
      const char *k = K + (size_t)i * ROW;
      if (pf) {
        const char *ahead = k + (size_t)pf * ROW;
        _mm_prefetch(ahead, _MM_HINT_T0);
        _mm_prefetch(ahead + 64, _MM_HINT_T0);
        _mm_prefetch(ahead + 128, _MM_HINT_T0);
        _mm_prefetch(ahead + 192, _MM_HINT_T0);
      }
      if ((feat & F_DOT) && (feat & F_ROWX)) {
        /* tron per head: loads of Q lines 0, 1, 2; K line 0; Q line 3; K lines 1, 2, 3; one store */
        for (int o = 0; o < HEADS; o++) {
          const __m512i *q = Q + o * 4;
          const __m512bh q0 = (__m512bh)_mm512_load_si512(q + 0);
          ORDER();
          const __m512bh q1 = (__m512bh)_mm512_load_si512(q + 1);
          ORDER();
          const __m512bh q2 = (__m512bh)_mm512_load_si512(q + 2);
          ORDER();
          __m512 sum1 = _mm512_dpbf16_ps(_mm512_setzero_ps(), q0, (__m512bh)_mm512_load_si512(k + 0));
          ORDER();
          const __m512bh q3 = (__m512bh)_mm512_load_si512(q + 3);
          ORDER();
          __m512 sum2 = _mm512_dpbf16_ps(_mm512_setzero_ps(), q1, (__m512bh)_mm512_load_si512(k + 64));
          ORDER();
          sum1 = _mm512_dpbf16_ps(sum1, q2, (__m512bh)_mm512_load_si512(k + 128));
          ORDER();
          sum2 = _mm512_dpbf16_ps(sum2, q3, (__m512bh)_mm512_load_si512(k + 192));
          ORDER();
          S[o * TOK + i] = _mm512_reduce_add_ps(_mm512_add_ps(sum1, sum2));
        }
      } else if (feat & F_DOT) {
        /* the load order of levels 2 and 3 (run_batch as compiled): Q line 0, K line 0, Q 1, K 1, Q 2, Q 3,
         * K 2, K 3; one store */
        for (int o = 0; o < HEADS; o++) {
          const __m512i *q = Q + o * 4;
          const __m512bh q0 = (__m512bh)_mm512_load_si512(q + 0);
          ORDER();
          const __m512bh y0 = (__m512bh)_mm512_load_si512(k + 0);
          ORDER();
          const __m512bh q1 = (__m512bh)_mm512_load_si512(q + 1);
          ORDER();
          const __m512bh y1 = (__m512bh)_mm512_load_si512(k + 64);
          ORDER();
          const __m512bh q2 = (__m512bh)_mm512_load_si512(q + 2);
          ORDER();
          const __m512bh q3 = (__m512bh)_mm512_load_si512(q + 3);
          ORDER();
          const __m512bh y2 = (__m512bh)_mm512_load_si512(k + 128);
          ORDER();
          const __m512bh y3 = (__m512bh)_mm512_load_si512(k + 192);
          ORDER();
          __m512 sum1 = _mm512_dpbf16_ps(_mm512_setzero_ps(), q0, y0);
          __m512 sum2 = _mm512_dpbf16_ps(_mm512_setzero_ps(), q1, y1);
          sum1 = _mm512_dpbf16_ps(sum1, q2, y2);
          sum2 = _mm512_dpbf16_ps(sum2, q3, y3);
          S[o * TOK + i] = _mm512_reduce_add_ps(_mm512_add_ps(sum1, sum2));
        }
      } else {
        for (int o = 0; o < nheads; o++) {
          __m512i a = _mm512_add_epi32(_mm512_load_si512(k + 0), _mm512_load_si512(k + 64));
          __m512i d = _mm512_add_epi32(_mm512_load_si512(k + 128), _mm512_load_si512(k + 192));
          S[o * TOK + i] = (float)(_mm512_reduce_add_epi32(_mm512_add_epi32(a, d)) & 0xffff);
        }
      }
    }
    uint64_t t2 = __rdtsc();
    uint64_t d = t2 - t1;
    t1 = t2;
    r->k += d;
    r->bpos[b] += d;
    r->nblk++;
    r->slow15 += d >= c->thr15;
    r->slow20 += d >= c->thr20;
    if (w->samples && w->nsamples < w->cap) w->samples[w->nsamples++] = (uint32_t)d;
  }
  if (feat & F_EXP) {
    if (feat & F_EXACT) {
      if (!(feat & F_CHECKS) || (uint32_t)SL64(SL_NREL) != 0) stepd_exact(slot, S, W, Q, feat);
      r->check += w->sstars[kvh * HEADS] + w->sstars[kvh * HEADS + HEADS - 1];
    } else {
      softmax_v(w, S, W, c->scr, w->kv + blk * KVBYTES + KBYTES, was_valid, feat);
      r->check += w->sstar[0] + w->sstar[HEADS - 1];
    }
    uint64_t t3 = __rdtsc();
    r->smv += t3 - t1;
  } else {
    r->check += S[0] + S[(nheads - 1) * TOK + TOK - 1];
  }
  res->pre += acc.pre;
  res->k += acc.k;
  res->smv += acc.smv;
  res->nblk += acc.nblk;
  res->slow15 += acc.slow15;
  res->slow20 += acc.slow20;
  for (int b = 0; b < TOK / BLK; b++) res->bpos[b] += acc.bpos[b];
  res->check += acc.check;
}

enum {
  FEAT_L3 = F_STORE16 | F_DOT | F_INIT | F_MKQ | F_EXP | F_V | F_VSTAR,
  FEAT_L4 = FEAT_L3 | F_EXACT,
  FEAT_L4X = FEAT_L4 | F_ROWX,   /* -f 0x2ff: level 4 and the dot products in tron's load order */
  FEAT_L4C = FEAT_L4 | F_CHECKS, /* -f 0x1ff: level 4, the per-row code and the lookup calls */
  FEAT_L5 = FEAT_L4 | F_CHECKS | F_ROWX
};

typedef void visit_fn(const struct vctx *c, struct result *res, size_t blk, int kvh, int was_valid);

static __attribute__((noinline)) void visit_gen(const struct vctx *c, struct result *res, size_t blk, int kvh,
    int was_valid) {
  visit_x(c, res, blk, kvh, was_valid, c->feat, c->pf, c->slot, c->S, c->Q, c->W);
}

static __attribute__((noinline)) void visit_l4(const struct vctx *c, struct result *res, size_t blk, int kvh,
    int was_valid) {
  visit_x(c, res, blk, kvh, was_valid, FEAT_L4, 0, c->slot, c->S, c->Q, c->W);
}

static __attribute__((noinline)) void visit_l5(const struct vctx *c, struct result *res, size_t blk, int kvh,
    int was_valid) {
  visit_x(c, res, blk, kvh, was_valid, FEAT_L5, 0, c->slot, c->S, c->Q, c->W);
}

/* The two halves of the step from level 4 to level 5, each with constant
 * masks as well (not for -p frame). */
static __attribute__((noinline)) void visit_l4x(const struct vctx *c, struct result *res, size_t blk, int kvh,
    int was_valid) {
  visit_x(c, res, blk, kvh, was_valid, FEAT_L4X, 0, c->slot, c->S, c->Q, c->W);
}

static __attribute__((noinline)) void visit_l4c(const struct vctx *c, struct result *res, size_t blk, int kvh,
    int was_valid) {
  visit_x(c, res, blk, kvh, was_valid, FEAT_L4C, 0, c->slot, c->S, c->Q, c->W);
}

/* -p frame: the block of tron's kernel function: the slots at the start, S
 * 1,472 bytes above the start, Q 8,192 bytes above S; 13,824 bytes, aligned
 * to 64 bytes. The block is the lowest part of the stack of the visit
 * function, so the calls of the visit (expf, the lookups, the query build)
 * write their return addresses 8 bytes below the block, as in tron. Q has
 * the offset of S; the Q value of -s is not used. */
struct tron_frame {
  char low[SL_S];
  float S[HEADS * TOK];
  char mid[SL_Q - SL_S - HEADS * TOK * 4];
  __m512i Q[HEADS * 4];
  char top[64];
};

/* No stack probes in the visit functions of -p frame: the probes of the
 * compiler would read and write 8 bytes in S and in Q at the start of every
 * visit. tron's kernel has no such probes. */
#define NOPROBE __attribute__((noinline, optimize("no-stack-clash-protection")))

static inline __attribute__((always_inline)) void visit_frame_x(const struct vctx *c, struct result *res, size_t blk,
    int kvh, int was_valid, const int feat, const int pf) {
  char *f = __builtin_alloca_with_align(sizeof(struct tron_frame), 512);
  char *sp;
  __asm__ volatile("mov %%rsp, %0" : "=r"(sp));
  worker_t *w = c->w;
  float *S = (float *)(f + SL_S);
  w->frame_s = (uintptr_t)S;
  w->frame_gap = (long)(f - sp);
  if (__builtin_expect(blk == (size_t)-1, 0)) return; /* the caller asked for the address only */
  w->addr_s = (uintptr_t)S;
  w->addr_q = (uintptr_t)(f + SL_Q);
  if (feat & (F_EXACT | F_CHECKS)) slots_init(w, f);
  visit_x(c, res, blk, kvh, was_valid, feat, pf, f, S, (__m512i *)(f + SL_Q), g_expsep ? c->W : S);
}

static NOPROBE void visit_frame_gen(const struct vctx *c, struct result *res, size_t blk, int kvh,
    int was_valid) {
  visit_frame_x(c, res, blk, kvh, was_valid, c->feat, c->pf);
}

static NOPROBE void visit_frame_l4(const struct vctx *c, struct result *res, size_t blk, int kvh,
    int was_valid) {
  visit_frame_x(c, res, blk, kvh, was_valid, FEAT_L4, 0);
}

static NOPROBE void visit_frame_l5(const struct vctx *c, struct result *res, size_t blk, int kvh,
    int was_valid) {
  visit_frame_x(c, res, blk, kvh, was_valid, FEAT_L5, 0);
}

/* ---- waits between jobs, as tron's pool threads (h/tron/system/mwaitx.cpp) ---- */

/* Watch the line of 'trig' and wait for at most 'cycles' ticks. Returns 1 when
 * the value differs from 'old'.
 *   mwaitx  AMD: MONITORX, check, MWAITX with a timer (hint C0, as tron)
 *   tsx     Intel with RTM: a transaction that reads the line; TPAUSE inside
 *   pause   one PAUSE (tron's code for Intel CPUs without RTM)
 *   spin    nothing (tron's code for AMD CPUs without MWAITX) */
static inline __attribute__((always_inline)) int mon_wait(volatile uint64_t *trig, uint64_t old, uint64_t cycles) {
  if (g_wait_used == W_MWAITX) {
    __asm__ volatile("monitorx" : : "a"(trig), "c"(0), "d"(0));
    if (*trig != old) return 1;
    if (cycles > g_cyc_mwait_min) {
      const uint32_t timeout = (uint32_t)cycles - 300;
      __asm__ volatile("mwaitx" : : "a"(0xF0), "c"(2), "b"(timeout));
    }
    return 0;
  }
  if (g_wait_used == W_TSX) {
    __asm__ volatile goto("xbegin %l[aborted]" : : : "eax", "memory" : aborted);
    if (*trig != old) {
      __asm__ volatile("xend" ::: "memory");
      return 1;
    }
    {
      const uint64_t deadline = __rdtsc() + 2048;
      do {
        const uint64_t tp = __rdtsc() + 140;
        __asm__ volatile("tpause %%ecx" : : "a"((uint32_t)tp), "d"((uint32_t)(tp >> 32)), "c"(1) : "memory");
      } while (__rdtsc() < deadline);
    }
    __asm__ volatile("xend" ::: "memory");
    return 0;
  aborted:
    return 0;
  }
  if (g_wait_used == W_PAUSE) _mm_pause();
  return 0;
}

/* tron's pool thread: wait for a change of the doorbell for at most 10 us,
 * look, wait again. */
static inline __attribute__((always_inline)) void wait_change(volatile uint64_t *trig, uint64_t old) {
  while (*trig == old) {
    uint64_t wc = g_cyc_10us, now = __rdtsc();
    const uint64_t end = now + wc;
    while (*trig == old && now < end) {
      if (wc > end - now) wc = end - now;
      if (mon_wait(trig, old, wc)) break;
      now = __rdtsc();
    }
  }
}

/* Idle until the tick counter passes 'deadline' (tron: delay_ns). */
static inline __attribute__((always_inline)) void wait_until(uint64_t deadline) {
  uint64_t now;
  while ((now = __rdtsc()) < deadline) {
    if (g_wait_used == W_MWAITX || g_wait_used == W_TSX) (void)mon_wait((volatile uint64_t *)&g_never.v, 0, deadline - now);
    else if (g_wait_used == W_PAUSE) _mm_pause();
  }
}

static int detect_wait(void) {
  unsigned a, b, c, d;
  char v[13];
  __cpuid(0, a, b, c, d);
  memcpy(v, &b, 4);
  memcpy(v + 4, &d, 4);
  memcpy(v + 8, &c, 4);
  v[12] = 0;
  if (!strcmp(v, "AuthenticAMD")) {
    __cpuid(0x80000000u, a, b, c, d);
    if (a >= 0x80000001u) {
      __cpuid(0x80000001u, a, b, c, d);
      if (c & (1u << 29)) return W_MWAITX;
    }
    return W_PAUSE;
  }
  if (!strcmp(v, "GenuineIntel") && __get_cpuid_count(7, 0, &a, &b, &c, &d) && (b & (1u << 11)) && (c & (1u << 5)))
    return W_TSX;
  return W_PAUSE;
}

/* tron: after the join, one thread per token adds the results of the threads
 * that worked for this token. Here the first thread of every group of g_fold
 * threads reads the results of the others of its group. */
static __attribute__((noinline)) void fold(worker_t *w) {
  __m512 acc = _mm512_setzero_ps();
  float s = 0;
  for (int k = 1; k < g_fold && w->id + k < g_threads; k++) {
    const worker_t *o = &g_w[w->id + k];
    for (int h = 0; h < 2 * HEADS; h++) s += o->sstars[h] + o->mstars[h];
    for (int i = 0; i < 2 * HEADS * 128; i += 16)
      acc = _mm512_add_ps(acc, _mm512_castsi512_ps(_mm512_slli_epi32(
                                   _mm512_cvtepu16_epi32(_mm256_load_si256((const __m256i *)(o->vstar16 + i))), 16)));
  }
  w->foldsum += s + _mm512_reduce_add_ps(acc);
}

/* One batch of visits with the arrays at the given places.
 * Plain mode: 'visits' visits, one after the other.
 * Job mode (tron: run_attention_job): the batch is a row of jobs. Thread 0
 * publishes a job when all other threads wait for it and the idle gap has
 * passed. Every thread runs its sections (one per KV head) and takes 1 from
 * the counter of the KV head after each. Then it polls both counters with no
 * pause until they are 0 (tron: run_joins). */
static inline __attribute__((always_inline)) void run_x_body(worker_t *w, char *pool, const struct setting *st,
    size_t visits, char *slot, float *S, __m512i *Q) {
  struct vctx c;
  c.w = w;
  c.slot = slot;
  c.S = S;
  c.Q = Q;
  c.W = g_expsep ? (float *)place(pool + 2 * WIN, st->w) : S; /* -p frame: the visit function takes its own S */
  c.scr = place(pool + 3 * WIN, g_scr_off);
  c.feat = g_feat;
  c.pf = g_prefetch;
  c.thr15 = w->thr15;
  c.thr20 = w->thr20;
  struct result r, rf;
  struct jres j;
  memset(&r, 0, sizeof r);
  memset(&rf, 0, sizeof rf);
  memset(&j, 0, sizeof j);
  w->addr_s = (uintptr_t)S;
  w->addr_q = (uintptr_t)Q;
  w->addr_w = (uintptr_t)c.W;
  w->addr_pool = (uintptr_t)pool;
  w->nsamples = 0;
  const int fast = c.pf ? 0 : c.feat == FEAT_L5 ? 5 : c.feat == FEAT_L4 ? 4 : c.feat == FEAT_L4X ? 6 :
                   c.feat == FEAT_L4C ? 7 : 0;
  visit_fn *visit;
  if (slot) {
    if (c.feat & (F_EXACT | F_CHECKS)) slots_init(w, slot);
    visit = fast == 5 ? visit_l5 : fast == 4 ? visit_l4 : fast == 6 ? visit_l4x : fast == 7 ? visit_l4c : visit_gen;
  } else {
    visit = fast == 5 ? visit_frame_l5 : fast == 4 ? visit_frame_l4 : visit_frame_gen;
    if (visits == 0) {
      visit(&c, &r, (size_t)-1, 0, 0);
      return;
    }
  }
  size_t done = 0;
  const uint64_t tstart = __rdtsc();
  if (!g_job) {
    for (size_t v = 0; v < visits; v++) visit(&c, &r, next_block(w), 0, (v % g_calls) != 0);
    done = visits;
  } else {
    const size_t vis = g_calls, njobs = (visits + vis - 1) / vis;
    const uint64_t others = (uint64_t)(g_threads - 1);
    uint64_t t_end = tstart, t_pub = tstart, t_pub_prev = tstart;
    for (size_t job = 0; job < njobs; job++) {
      const uint64_t tw0 = __rdtsc();
      if (w->id == 0) {
        while (atomic_load_explicit(&g_jarr.v, memory_order_acquire) < others) _mm_pause();
        if (g_gap) wait_until(t_end + g_gap);
        atomic_store(&g_jarr.v, 0);
        atomic_store(&g_jdone.v, 0);
        atomic_store(&g_jleft.left[0], g_threads);
        atomic_store(&g_jleft.left[1], g_jsec == 2 ? g_threads : 0);
        t_pub = __rdtsc();
        if (job) j.cycle += t_pub - t_pub_prev;
        t_pub_prev = t_pub;
        atomic_store_explicit(&g_jstart.v, w->jseen + 1, memory_order_release);
      } else {
        atomic_fetch_add(&g_jarr.v, 1);
        wait_change((volatile uint64_t *)&g_jstart.v, w->jseen);
      }
      w->jseen++;
      const uint64_t tb0 = __rdtsc();
      j.wait += tb0 - tw0;
      const size_t nv = vis + (g_uneven && ((size_t)w->id + job) % (size_t)g_uneven == 0);
      const size_t n0 = g_jsec == 2 ? (nv + 1) / 2 : nv;
      for (size_t v = 0; v < nv; v++) {
        if (v == n0) atomic_fetch_sub(&g_jleft.left[0], 1);
        const size_t blk = next_block(w);
        const uint64_t tv0 = __rdtsc();
        visit(&c, v ? &r : &rf, blk, v >= n0, v != 0 && v != n0);
        const uint64_t tv1 = __rdtsc();
        if (v) {
          j.later += tv1 - tv0;
          j.nlater++;
        } else {
          j.first += tv1 - tv0;
          j.nfirst++;
        }
      }
      if (n0 >= nv) atomic_fetch_sub(&g_jleft.left[0], 1);
      if (g_jsec == 2) atomic_fetch_sub(&g_jleft.left[1], 1);
      const uint64_t tb1 = __rdtsc();
      j.busy += tb1 - tb0;
      {
        int todo0 = 1, todo1 = 1;
        while (todo0 | todo1) {
          if (todo0 && atomic_load_explicit(&g_jleft.left[0], memory_order_acquire) == 0) todo0 = 0;
          if (todo1 && atomic_load_explicit(&g_jleft.left[1], memory_order_acquire) == 0) todo1 = 0;
        }
      }
      const uint64_t tb2 = __rdtsc();
      j.join += tb2 - tb1;
      if (g_fold && w->id % g_fold == 0) fold(w);
      const uint64_t tb3 = __rdtsc();
      j.fold += tb3 - tb2;
      atomic_fetch_add(&g_jdone.v, 1);
      if (w->id == 0) {
        while (atomic_load_explicit(&g_jdone.v, memory_order_acquire) <= others) {
        }
        t_end = __rdtsc();
        const uint64_t layer = t_end - t_pub;
        j.layer += layer;
        if (layer > j.layer_max) j.layer_max = layer;
        j.sect += tb2 - t_pub;
      }
      done += nv;
    }
    if (w->id == 0) j.cycle += t_end - t_pub_prev;
    j.jobs = njobs;
    j.fpre = rf.pre;
    j.fk = rf.k;
    j.fsmv = rf.smv;
    for (int b = 0; b < 4; b++) j.fb[b] = rf.bpos[b];
    r.pre += rf.pre;
    r.k += rf.k;
    r.smv += rf.smv;
    r.nblk += rf.nblk;
    r.slow15 += rf.slow15;
    r.slow20 += rf.slow20;
    for (int b = 0; b < 4; b++) r.bpos[b] += rf.bpos[b];
    r.check += rf.check;
  }
  r.wall = __rdtsc() - tstart;
  if (!slot && !g_expsep) w->addr_w = w->addr_s;
  w->r = r;
  w->j = j;
  w->nvis = done;
}

/* The arrays in the pool (thread-local, stack or heap), each at its own
 * offset. The slot block lies 1,472 bytes below S, or at the offset of -a. */
static __attribute__((noinline)) void run_x_pool(worker_t *w, char *pool, const struct setting *st, size_t visits) {
  float *S = place(pool + 0 * WIN, st->s);
  __m512i *Q = place(pool + 1 * WIN, st->q);
  char *slot = g_slot_off < 0 ? (char *)S - SL_S : (char *)place(pool + 4 * WIN, g_slot_off);
  run_x_body(w, pool, st, visits, slot, S, Q);
}

/* -p frame: every visit runs in a function that has tron's block at its stack
 * pointer (visit_frame_x). run_x_body gets no places for S and Q. With 0
 * visits it asks one visit function for the address of its block. */
static __attribute__((noinline)) void run_x_frame(worker_t *w, char *pool, const struct setting *st, size_t visits) {
  run_x_body(w, pool, st, visits, NULL, NULL, NULL);
}

/* Move the stack down by 'pad' bytes, then call run_x_frame. */
static __attribute__((noinline)) void call_frame(worker_t *w, char *pool, const struct setting *st, size_t visits,
    size_t pad) {
  volatile char *p = __builtin_alloca(pad + 64);
  p[0] = 1;
  run_x_frame(w, pool, st, visits);
  p[1] = 2; /* the pad stays until the call has ended */
}

static void run_any(worker_t *w, char *pool, const struct setting *st, size_t visits) {
  if (!g_newpath) {
    run_batch(w, pool, st, visits);
    w->nvis = visits;
  } else if (g_place == 3) {
    /* Ask where the block lies with no pad. Then move the stack down so that the block starts at the stack
     * pointer of the visit function (16-byte steps) and S has the wanted offset (64-byte steps). */
    call_frame(w, pool, st, 0, 0);
    const size_t fine = (size_t)(64 - w->frame_gap) & 63;
    const size_t pad = (size_t)(w->frame_s - (uintptr_t)w->frame_gap - fine - (uintptr_t)st->s) & (PAGE - 1);
    call_frame(w, pool, st, visits, pad + fine);
    if ((w->addr_s & (PAGE - 1)) != (uintptr_t)st->s || w->frame_gap != 0) {
      fprintf(stderr, "kvhello: -p frame: S is at offset %lu (wanted %d), block %ld bytes above the stack pointer "
                      "(wanted 0)\n", (unsigned long)(w->addr_s & (PAGE - 1)), st->s, w->frame_gap);
      exit(3);
    }
  } else {
    run_x_pool(w, pool, st, visits);
  }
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
  char stack_pool[PAGE + POOL] __attribute__((aligned(64)));
  char *pool = g_place == 1 ? stack_pool : g_place == 2 ? w->heap_pool : tls_pool;
  memset(pool, 0, PAGE + POOL);
  pool += PAGE;
  /* First touch on the CPU of this thread: fill the K and V rows. */
  uint64_t seed = g_seed + 0x1234567ull * (uint64_t)(w->id + 1);
  uint16_t *p = (uint16_t *)w->kv;
  for (size_t i = 0; i < g_blocks * KVBYTES / 2; i++) p[i] = rnd_bf16(&seed);
  uint16_t *qs = (uint16_t *)w->qsrc;
  for (int i = 0; i < 2 * HEADS * 128; i++) qs[i] = rnd_bf16(&seed); /* the second half: KV head 1 of job mode */
  for (int i = 0; i < HEADS * 128; i++) w->vstar[i] = 0;
  /* levels 4 to 6: the result area and the records that the kernel reads */
  memset(w->scratch, 0, 5 * PAGE);
  w->vstar16 = (uint16_t *)w->scratch;
  w->sstars = (float *)(w->scratch + 0x4000);
  w->mstars = (float *)(w->scratch + 0x4100);
  memset(w->rec, 0, PAGE);
  w->book = w->rec;
  w->page = w->rec + 256 + 64;  /* page record number 1 */
  w->range = w->rec + 512;      /* 2 range records of 1,216 bytes */
  {
    uint64_t *tab = (uint64_t *)(w->rec + 512 + 2 * 0x4c0);
    for (int i = 0; i < 64; i++) tab[i] = (uint64_t)i;
    *(uint64_t *)(w->book + 0x00) = 16;                              /* number of page records */
    *(uint64_t *)(w->book + 0x70) = (uint64_t)(uintptr_t)(w->rec + 256); /* first page record */
    *(uint64_t *)(w->book + 0x88) = g_blocks;                        /* storage offsets: count */
    *(uint64_t *)(w->book + 0x90) = 0;                               /* storage offsets: first */
    *(uint64_t *)(w->book + 0x98) = (uint64_t)(uintptr_t)w->kv;      /* first kv block */
    *(uint64_t *)(w->book + 0xa0) = 0;                               /* kv blocks between two KV heads */
    *(uint64_t *)(w->book + 0xa8) = (uint64_t)(uintptr_t)tab;
    *(uint64_t *)(w->page + 0x00) = (uint64_t)(uintptr_t)w->book;
    *(uint32_t *)(w->page + 0x08) = 0;                               /* first row */
    *(uint32_t *)(w->page + 0x0c) = TOK;                             /* rows */
    *(uint64_t *)(w->range + 0x00) = 0;
    *(uint64_t *)(w->range + 0x08) = (uint64_t)1 << 40;              /* end of the range */
    *(uint64_t *)(w->range + 0x80) = ~(uint64_t)0;                   /* mask word 0 */
  }
  w->walk = seed | 1;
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
      w->cap = (g_newpath ? 2 * g_batch + 16 : g_batch) * (TOK / BLK);
      if (!w->samples) w->samples = malloc(w->cap * sizeof(uint32_t));
      run_any(w, pool, &g_set[0], g_batch);
      qsort(w->samples, w->nsamples, sizeof(uint32_t), cmp_u32);
      uint64_t med = w->samples[w->nsamples / 2];
      w->thr15 = med * 3 / 2;
      w->thr20 = med * 2;
      if (!g_dump) {
        free(w->samples);
        w->samples = NULL;
      }
    } else {
      run_any(w, pool, &g_set[cur], g_batch);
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
      "  -L n        level 0..6 (default 3), see the head of kvhello.c\n"
      "  -f mask     feature mask in place of the level preset\n"
      "  -s S[:Q[:W]]  one setting: offsets of S, Q, W modulo 4096 (repeat; Q and W default to S)\n"
      "  -S step     settings 0, step, 2*step ... below 4096 for S = Q = W\n"
      "  -x          the exp results go to the separate array W\n"
      "  -p place    tls (default), stack, heap; frame = S and Q in a stack block laid out as tron's kernel\n"
      "              function (Q takes the offset of S)\n"
      "  -t n        threads (default 1)\n"
      "  -c list     CPUs for the threads, e.g. 4-11,20 (default: not pinned)\n"
      "  -b n        kv blocks per thread, 32 KiB each (default 4096 = 128 MiB)\n"
      "  -d n        distance in kv blocks from one visit to the next (default 1); 0 = a random block\n"
      "  -n n        visits per batch (default 512)\n"
      "  -r n        repetitions of the whole setting list (default 20)\n"
      "  -j n        visits per call: the first visit of a call starts a new result (default 8);\n"
      "              in job mode: visits per job (default 3)\n"
      "  -P n        software prefetch of the K row n rows ahead (default 0 = none)\n"
      "  -m kind     memory of the kv blocks: 4k (default), thp, file:<path in hugetlbfs>, h2m, h1g\n"
      "  -k bytes    shift of the kv blocks inside their memory page (multiple of 64, default 0)\n"
      "  -q bytes    offset of the scratch row modulo 4096 (default 1024)\n"
      "  -w n        warm-up batches (default 2)\n"
      "  -z          threads sleep between batches instead of spinning\n"
      "  -D file     write the ticks of every block of every batch to a binary file\n"
      "  -J 0|1      job mode off or on (default: on at level 6)\n"
      "  -W kind     wait for the next job: auto (default), mwaitx, tsx, pause, spin\n"
      "  -g gap      idle time before a job: ticks, or with a unit as 50us, 200us, 5000ns (default 0)\n"
      "  -u k        one more visit in a job when (thread + job) is a multiple of k (default 0 = never)\n"
      "  -e n        sections per job: 2 (default, one per KV head) or 1\n"
      "  -o k        after a job the first thread of every k threads reads the results of the others (default 0)\n"
      "  -a off      offset of the slot block modulo 4096 (default: 1,472 bytes below S, as tron)\n");
  exit(2);
}

int main(int argc, char **argv) {
  int opt, step = 0;
  while ((opt = getopt(argc, argv, "L:f:s:S:xp:t:c:b:d:n:r:j:P:m:k:q:w:zD:hJ:W:g:u:e:o:a:")) != -1) {
    switch (opt) {
      case 'L': g_level = atoi(optarg); break;
      case 'f': g_feat = (int)strtol(optarg, NULL, 0); break;
      case 's': add_setting(optarg); break;
      case 'S': step = atoi(optarg); break;
      case 'x': g_expsep = 1; break;
      case 'p':
        g_place = !strcmp(optarg, "tls") ? 0 : !strcmp(optarg, "stack") ? 1 : !strcmp(optarg, "heap") ? 2 :
                  !strcmp(optarg, "frame") ? 3 : -1;
        if (g_place < 0) usage();
        break;
      case 't': g_threads = atoi(optarg); break;
      case 'c': parse_cpus(optarg); break;
      case 'b': g_blocks = strtoull(optarg, NULL, 0); break;
      case 'd': g_stride = strtoull(optarg, NULL, 0); break;
      case 'n': g_batch = strtoull(optarg, NULL, 0); break;
      case 'r': g_reps = strtoull(optarg, NULL, 0); break;
      case 'j': g_calls = strtoull(optarg, NULL, 0); g_calls_set = 1; break;
      case 'J': g_job = atoi(optarg) != 0; break;
      case 'W':
        g_wait = -1;
        for (int i = 0; i < 5; i++)
          if (!strcmp(optarg, g_wait_name[i])) g_wait = i;
        if (g_wait < 0) usage();
        break;
      case 'g': g_gap_arg = optarg; break;
      case 'u': g_uneven = atoi(optarg); break;
      case 'e': g_jsec = atoi(optarg); break;
      case 'o': g_fold = atoi(optarg); break;
      case 'a': g_slot_off = atoi(optarg); break;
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
    static const int preset[7] = {0, F_STORE16, F_STORE16 | F_DOT | F_INIT | F_MKQ, FEAT_L3, FEAT_L4, FEAT_L5,
        FEAT_L5};
    if (g_level < 0 || g_level > 6) usage();
    g_feat = preset[g_level];
  }
  if (g_job < 0) g_job = g_level == 6;
  if (g_job && !g_calls_set) g_calls = 3;
  g_newpath = (g_feat & (F_EXACT | F_CHECKS | F_ROWX)) || g_job || g_place == 3 || g_stride == 0;
  if (g_threads < 1 || g_blocks < 1 || g_calls < 1 || g_batch < 1 || (g_kvoff & 63) || g_kvoff >= PAGE ||
      (g_scr_off & 63) || g_stride >= g_blocks + (g_blocks == 1) || g_uneven < 0 || g_fold < 0 ||
      (g_jsec != 1 && g_jsec != 2) || (g_slot_off >= 0 && ((g_slot_off & 63) || g_slot_off >= PAGE)))
    usage();
  if ((g_feat & F_EXACT) && (g_feat & (F_STORE16 | F_DOT | F_EXP)) != (F_STORE16 | F_DOT | F_EXP)) {
    fprintf(stderr, "kvhello: the exact softmax part (mask 128) needs the masks 1, 2 and 16\n");
    return 2;
  }
  g_wait_used = detect_wait();
  if (g_wait != W_AUTO) {
    if ((g_wait == W_MWAITX || g_wait == W_TSX) && g_wait_used != g_wait) {
      fprintf(stderr, "kvhello: this CPU does not report the instructions for -W %s\n", g_wait_name[g_wait]);
      return 2;
    }
    g_wait_used = g_wait;
  }
  if (g_ncpus && g_ncpus < g_threads) {
    fprintf(stderr, "kvhello: %d threads need %d CPUs in -c\n", g_threads, g_threads);
    return 2;
  }

  g_tsc_hz = measure_tsc_hz();
  if (g_gap_arg) {
    char *end;
    const double x = strtod(g_gap_arg, &end);
    g_gap = !strcmp(end, "us") ? (uint64_t)(x * 1e-6 * g_tsc_hz) : !strcmp(end, "ns") ? (uint64_t)(x * 1e-9 * g_tsc_hz) :
            (uint64_t)x;
    if (x < 0 || (*end && strcmp(end, "us") && strcmp(end, "ns"))) usage();
  }
  g_cyc_10us = (uint64_t)(10e-6 * g_tsc_hz);
  g_cyc_mwait_min = (uint64_t)(300e-9 * g_tsc_hz) + 300;
  const size_t per_thread = g_blocks * KVBYTES;
  g_region_bytes = per_thread * (size_t)g_threads + PAGE;
  g_region = alloc_region(g_region_bytes);
  g_w = calloc((size_t)g_threads, sizeof(worker_t));
  for (int i = 0; i < g_threads; i++) {
    worker_t *w = &g_w[i];
    w->id = i;
    w->cpu = g_ncpus ? g_cpus[i] : -1;
    w->kv = g_region + g_kvoff + per_thread * (size_t)i;
    if (posix_memalign((void **)&w->qsrc, 64, 2 * HEADS * ROW) || posix_memalign((void **)&w->vstar, 64, HEADS * 128 * 4) ||
        posix_memalign((void **)&w->heap_pool, PAGE, PAGE + POOL) || posix_memalign((void **)&w->scratch, PAGE, 5 * PAGE) ||
        posix_memalign((void **)&w->rec, PAGE, PAGE))
      die("posix_memalign");
  }

  printf("# kvhello level=%d feat=0x%x threads=%d place=%s expsep=%d prefetch=%d blocks=%zu stride=%zu batch=%zu "
         "reps=%zu calls=%zu pages=%d kvoff=%zu scr_off=%d spin=%d\n",
      g_level, g_feat, g_threads, g_place == 0 ? "tls" : g_place == 1 ? "stack" : g_place == 2 ? "heap" : "frame",
      g_expsep, g_prefetch, g_blocks, g_stride, g_batch, g_reps, g_calls, g_pages, g_kvoff, g_scr_off, g_spin);
  printf("# tsc_hz=%.0f kv_bytes_per_thread=%zu\n", g_tsc_hz, per_thread);
  if (g_newpath)
    printf("# tronlike exact=%d checks=%d rowx=%d job=%d visits_per_job=%zu uneven=%d sections=%d wait=%s wait_asked=%s "
           "gap_ticks=%lu gap_ns=%.0f fold=%d walk=%s slots=%s\n",
        !!(g_feat & F_EXACT), !!(g_feat & F_CHECKS), !!(g_feat & F_ROWX), g_job, g_job ? g_calls : (size_t)0, g_uneven,
        g_jsec, g_job ? g_wait_name[g_wait_used] : "none", g_wait_name[g_wait], (unsigned long)g_gap,
        (double)g_gap / g_tsc_hz * 1e9, g_fold, g_stride ? "stride" : "random",
        g_place == 3 ? "frame" : g_slot_off < 0 ? "below-S" : "fixed");

  for (int i = 0; i < g_threads; i++)
    if (pthread_create(&g_w[i].th, NULL, worker, &g_w[i]) != 0) die("pthread_create");
  while (atomic_load(&g_ready) < g_threads) usleep(1000);
  print_smaps(g_w[0].kv);

  for (size_t i = 0; i < g_warm; i++) run_epoch(-2);
  for (int i = 0; i < g_threads; i++)
    printf("# thread %d cpu %d usual_block_ticks=%lu (%.1f ns) kv_page_offset=%lu pool=%p\n", i, g_w[i].cpu,
        (unsigned long)(g_w[i].thr20 / 2), (double)(g_w[i].thr20 / 2) / g_tsc_hz * 1e9,
        (unsigned long)((uintptr_t)g_w[i].kv & (PAGE - 1)), (void *)g_w[i].addr_pool);
  if (g_place == 3)
    printf("# frame thread 0: block at the stack pointer of the visit function + %ld bytes, S at %p\n",
        g_w[0].frame_gap, (void *)g_w[0].frame_s);
  if (g_job)
    printf("#cols J rep set s_off q_off w_off thread cpu jobs n_first first_ticks n_later later_ticks wait_ticks "
           "busy_ticks join_ticks fold_ticks first_pre first_k first_smv first_b0 first_b1 first_b2 first_b3\n"
           "#cols Y rep set s_off q_off w_off jobs layer_ticks layer_max_ticks sections_ticks cycle_ticks\n");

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
            g_set[cur].s, g_set[cur].q, g_set[cur].w, i, w->cpu, g_newpath ? w->nvis : g_batch, (unsigned long)r->pre,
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
      if (g_job) {
        for (int i = 0; i < g_threads; i++) {
          const worker_t *w = &g_w[i];
          const struct jres *j = &w->j;
          printf("J %zu %d %d %d %d %d %d %lu %lu %lu %lu %lu %lu %lu %lu %lu %lu %lu %lu %lu %lu %lu %lu\n", rep, cur,
              g_set[cur].s, g_set[cur].q, g_set[cur].w, i, w->cpu, (unsigned long)j->jobs, (unsigned long)j->nfirst,
              (unsigned long)j->first, (unsigned long)j->nlater, (unsigned long)j->later, (unsigned long)j->wait,
              (unsigned long)j->busy, (unsigned long)j->join, (unsigned long)j->fold, (unsigned long)j->fpre,
              (unsigned long)j->fk, (unsigned long)j->fsmv, (unsigned long)j->fb[0], (unsigned long)j->fb[1],
              (unsigned long)j->fb[2], (unsigned long)j->fb[3]);
        }
        const struct jres *j = &g_w[0].j;
        printf("Y %zu %d %d %d %d %lu %lu %lu %lu %lu\n", rep, cur, g_set[cur].s, g_set[cur].q, g_set[cur].w,
            (unsigned long)j->jobs, (unsigned long)j->layer, (unsigned long)j->layer_max, (unsigned long)j->sect,
            (unsigned long)j->cycle);
      }
    }
    fflush(stdout);
  }
  atomic_store(&g_cur, -1); /* stop */
  atomic_fetch_add_explicit(&g_epoch, 1, memory_order_release);
  for (int i = 0; i < g_threads; i++) pthread_join(g_w[i].th, NULL);
  if (getenv("KVHELLO_VSUM")) { /* for tests: the V sums of KV head 0 in both forms, and what the fold read */
    for (int i = 0; i < g_threads; i++) {
      double a = 0, b = 0;
      for (int k = 0; k < HEADS * 128; k++) {
        const uint32_t u = (uint32_t)g_w[i].vstar16[k] << 16;
        float f;
        memcpy(&f, &u, 4);
        a += fabsf(g_w[i].vstar[k]);
        b += fabsf(f);
      }
      printf("# vsum thread %d float=%.6g bf16=%.6g fold=%.6g\n", i, a, b, g_w[i].foldsum);
    }
  }
  if (dump) fclose(dump);
  return 0;
}
