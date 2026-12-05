/* kvmini4_load6.c - LAB COPY of kvmini4_load5.c (2026-12-04). Two changes:
 *   1  KV_QSRC=<n> puts the source of the 16 query rows (qsrc, 4 KiB on the heap, copied into Q in the prepare
 *      step of every visit) at the place n inside a 4 KiB page, the same for every lab thread. Without KV_QSRC
 *      (or with -1) qsrc lies where malloc puts it, as in all earlier copies: that place differs from thread to
 *      thread and changes with the number of threads.
 *   2  At the end the program prints one "A" line per lab thread with the addresses of its arrays.
 * Why: a check of the Intel runs found that the size of the place effect of W follows the place of qsrc from
 * thread to thread. The place of qsrc was read from another machine, so that was an inference. This copy reads
 * the addresses in the run itself and lets a run set the place.
 * The lab functions (batch, lookup, run, touch_extra) and the stream threads are not touched, and worker() gets
 * one call before its loop. Two fillers (LAB6_FILL bytes of code that never runs, LAB6_ROFILL bytes of read-only
 * data) keep every lab function and every constant at the same place inside a 4 KiB page as in kvmini4.load5.
 * Check after a build: objdump of the functions against load5, and the addresses with nm.
 * build: gcc -O2 -pthread -mavx512f -mavx512bw -mavx512dq -mavx512vl -mavx512bf16 -mfma -Wa,--defsym,LAB6_FILL=3744
 *        -DLAB6_ROFILL=3648 kvmini4_load6.c -o kvmini4.load6 -lm
 *
 * The header of kvmini4_load5.c follows.
 */
/* kvmini4_load5.c - LAB COPY of kvmini4_load4.c (2026-12-04). One change: three more stream modes (KV_STREAM).
 * Why: in the mode "copy" the compiler replaces the store loop of the source by ONE CALL OF memcpy FOR 1 MiB
 * (gcc -O2 does this; objdump shows "call memcpy@plt" in stream_thread of load3 and load4). The C library then
 * chooses the copy code at run time from the CPU vendor and the cache sizes, so the two test machines can run
 * different instructions in that mode. The new modes fix the instructions in the program itself:
 *       cploop  load 64 bytes, ORDINARY store of 64 bytes (the loop of the source, kept as a loop by an empty
 *               asm statement): the CPU reads the target line first. 3 line transfers per copied line.
 *       cpnt    load 64 bytes, NON-TEMPORAL store of 64 bytes (the target line is not read first).
 *               2 line transfers per copied line.
 *       movsb   one "rep movsb" instruction for each 1 MiB (the CPU's own copy code).
 * The mode "copy" stays as it is (memcpy), so that this binary repeats the earlier runs.
 * The lab functions (batch, lookup, worker, run) are not touched: check with objdump against load4.
 * build: gcc -O2 -pthread -mavx512f -mavx512bw -mavx512dq -mavx512vl -mavx512bf16 -mfma kvmini4_load5.c -o kvmini4.load5 -lm
 */
/* kvmini4_load4.c - LAB COPY of kvmini4_load3.c (2026-12-04). One change: the environment variable KV_EXTRA=n
 * (0 to 8, default 0) gives every lab thread n extra thread-local arrays of 4,096 bytes and keeps them in the
 * first-level data cache: the thread loads one byte of each of their lines before the K rows 0, 16, 32 and 48 of
 * the row loop and at the start of the softmax step of every query row (20 times per visit).
 * Why: a test of a hypothesis. In one visit every set of the first-level data cache gets these lines in use at
 * the same time: 4 lines of the V rows, and one line each of W, S, Q and the V sums (8 lines), plus the K rows
 * and the copy source of Q. The EPYC 9654 core has 8 ways (lines per set) in this cache, the Xeon 6962P core has
 * 12. An extra array takes one way of every set for as long as it is kept in use. With 4 extra arrays the Intel
 * core has 8 ways left for the lines of the visit, as the AMD core has. If the size difference of the place
 * effect between the two CPUs comes from the number of ways, the Intel effect must grow with KV_EXTRA=4.
 * With KV_EXTRA=0 no extra line is loaded (the two calls are skipped), and the program must behave as
 * kvmini4.load3. The code of the stream threads is unchanged.
 */
/* kvmini4_load3.c - LAB COPY of kvmini4_load2.c (2026-12-04). Two changes, both in the stream threads only:
 * (1) the environment variable KV_STREAM chooses what a stream thread does with its 48 MiB:
 *       read  (default) read it again and again, as in kvmini4_load2.c
 *       fill  write it again and again with ordinary 64-byte stores. The CPU first reads every line from memory
 *             (it must own the line before a store) and later writes it back: 2 line transfers per written line.
 *       nt    write it with non-temporal 64-byte stores (the line goes to memory without the read): 1 transfer.
 *       copy  copy the first 24 MiB into the second 24 MiB with ordinary stores: 3 transfers per copied line.
 * (2) every stream thread counts the MiB it has handled. The program prints the rate per stream thread over the
 *     time of the measured rounds.
 * Why: on delphi-3b35 (Intel Xeon 6962P) the read streams did not bring the memory path to its limit (36 cores
 * kept 12.4 GB/s each). The write forms put more line transfers per second on the memory path from one core.
 * The code of the lab threads (batch) is unchanged.
 */
/* kvmini4_load2.c - LAB COPY of kvmini4_load.c (2026-12-04). One change: the record of every thread (worker_t)
 * is aligned to 128 bytes and has two cache lines of its own. In kvmini4_load.c the records have 72 bytes and lie
 * side by side, so the store of `pos` by one thread hits a cache line that the next thread reads in every visit
 * (found by a reviewer of the code). The change must not alter the offset effect. Everything else is unchanged.
 */
/* LAB COPY kvmini4_load.c of kvmini4.c: the lab threads of kvmini4 plus "stream threads" in the same program.
 * A stream thread reads 48 MiB of its own ordinary memory again and again (no arrays at special offsets).
 * usage: kvmini4.load LAB-CPU-LIST STREAM-CPU-LIST [SLOW-W [FAST-W [PREFETCH-ROWS [MEMORY-ORDER]]]]
 *        STREAM-CPU-LIST "-" = no stream threads.
 * Why: on the AMD EPYC 9654 the offset effect of kvmini4 depends on the load. With 2 lab threads and 4 stream
 * threads in each of the 6 third-level cache groups of one CPU half (CPUs 96-143 of andoria-07), W at 64 against
 * 1,088 changes the time of a visit by +145 to +150 % (measured with the separate load program membw).
 * It prints one line per lab thread (T lines) after the normal output. The batch code is unchanged.
 *
 * ---- text of kvmini4.c follows ----
 * kvmini4.c - a small program in which the place of one thread-local array decides how fast a loop over
 * OTHER memory runs. Written for the AMD EPYC 9654 (Zen 4 core). It is the short form of level 4 of kvhello.c.
 *
 * Background: tron is an inference program for language models. Its attention kernel compares the query rows
 * of the token in work with the key rows (K) of earlier tokens, and mixes their value rows (V) by the result.
 * A "block" here holds 64 K rows and 64 V rows of 256 bytes each (128 numbers in bf16, a 16-bit float format).
 * A "line" is 64 bytes: one cache line, one 512-bit register. Every thread repeats a "visit", the work of that
 * kernel on one block:
 *   0. prepare: fill the score array S with -inf, copy the 16 query rows into the array Q
 *   1. row loop: 64 K rows, each against the 16 query rows -> 1,024 scores, stored into S
 *   2. softmax step, once per query row, in the form of tron's compiled kernel:
 *      2a. scale the 64 scores of the row, store them into the array W
 *      2b. take their maximum, compute exp(score - maximum), store the results into W again
 *      2c. call a small function that tells where the V rows of the block lie
 *      2d. weighted sums over the 64 V rows; the weights are the exp results, read back from W
 *      2e. fold the sums into the results of the thread: V sums (bf16), sum of the weights, maximum
 * Every visit jumps 211 blocks ahead in an area of 128 MiB per thread, so the next K rows are not in a cache.
 * S, Q and W are 4,096-byte arrays in thread-local storage. The two settings of a run differ ONLY in the offset
 * of W inside its memory page. The row loop never touches W, and the row loop is the part that gets slower.
 *
 * Measured with kvhello level 4 (the same visit) on andoria-07 (2 x EPYC 9654) on 2026-12-04: 24 threads, 2 per
 * third-level cache group (8 cores share one such cache), K and V rows on 1 GiB pages, S and Q at offset 2,304:
 *   - W at 64: 6,064 ns per visit. W at 1,088: 5,663 ns. Difference +400 ns = +7.1 %. The row loop takes +386 ns
 *     of it (3,357 against 2,971 ns), the softmax step +13 ns (2,624 against 2,611 ns).
 *   - Scan of 64 offsets of W: slow at 0 to 192, 448 to 640, 2,496 to 2,688 and 4,032; fast at 768 to 1,600.
 *     The scan of tron itself over the offset of this array, on a second machine with this CPU, has the same
 *     shape (correlation 0.84 over 32 offsets).
 *   - With the simpler softmax step of kvhello level 3 (the form of kvmini.c) the same two offsets differ by
 *     +0.6 %.
 *   - Other run conditions (scans of 32 offsets; largest loss against the median offset): 48 threads as 4 per
 *     cache group +13.3 %; a prefetch request 8 K rows ahead +1.8 % (in place of +5.3 to +6.1 %). No slow offset
 *     with 1 thread, 2 threads in one cache group, 12 threads as 1 per group, 96 threads (all cores of a socket),
 *     K and V rows on 4 KiB pages or on transparent huge pages, or 32 MiB per thread.
 * kvmini4 ITSELF HAS NOT BEEN MEASURED on the AMD machine yet. At the desk its check sum equals kvhello's.
 *
 * Do not "clean up" the details below. The effect came with this form of the softmax step as a whole. No single
 * detail was tested alone, so each one stays until a test shows that it can go:
 *   - two stores per line of W (2a, 2b), each line stored before the next one is read
 *   - the sum of the weights from 4 loads of W (2e), not from the registers that still hold these values
 *   - the V sums of the results as bf16, updated by 8 loads and 8 stores of 32 bytes, with no scratch array
 *   - the V lines of a row pair read in rising order (LD and ORDER keep the written order of loads and stores)
 *   - the slot block 1,472 bytes below S, with the loads and stores that tron makes there in this step (the
 *     SLOT lines)
 *   - the lookup call per query row, with its answer of 24 bytes written over the first bytes of Q
 *   - the 8 sums of 2d as 8 named variables in registers. batch() is noinline for this. A sum kept in the stack
 *     frame removed the effect in kvmini.c. Check with objdump -d: in the loop with the 8 VDPBF16PS of 2d, no
 *     instruction may name rsp or rbp.
 *   - the run conditions: 1 GiB pages (the program warns when it gets none), 128 MiB per thread, 2 or 4 busy
 *     threads per third-level cache group
 * Wanted accesses to the stack in step 2: the return addresses of lookup() and expf(), and the local of lookup().
 * gcc 11.4 also keeps two pointers in the stack frame of batch() (8-byte loads and stores); kvhello has such
 * accesses too. Not wanted: a 64-byte register stored into the stack frame of batch().
 *
 * build: gcc -O2 -pthread -mavx512f -mavx512bw -mavx512dq -mavx512vl -mavx512bf16 -mfma kvmini4.c -o kvmini4 -lm
 * run:   ./kvmini4 CPU-LIST [SLOW-W-OFFSET [FAST-W-OFFSET [PREFETCH-ROWS]]]
 *        e.g. ./kvmini4 98-99,106-107,114-115,122-123,130-131,138-139,146-147,154-155,162-163,170-171,178-179,186-187
 * check: the column "softmax+V" (part 2) must show about 2.6 us on the EPYC 9654. The column "row loop" holds
 *        parts 0 and 1. The check sum must equal the sum of field 21 of the lines "R 0 1 ..." of:
 *        kvhello.h4 -L 4 -x -d 211 -b 4096 -n 1024 -w 2 -r 1 -t N -c CPU-LIST -s 2304:2304:64 -s 2304:2304:1088
 */
#define _GNU_SOURCE
#include <immintrin.h>
#include <math.h>
#include <pthread.h>
#include <sched.h>
#include <stdatomic.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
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

/* The slot block. tron's kernel function keeps its pointers and single values in its stack frame, each in a
 * "slot". Here the block lies in thread-local storage and ends where S starts, so every slot has the distance
 * to S that it has in tron. The numbers are the byte offsets of the slots inside the block. */
enum {
  SL_SIZE = 1472,
  SL_HEAD = 0x20, SL_KVHEAD = 0xf0, SL_BLOCK = 0x58, /* numbers: query row in work, KV head (0 here), block */
  SL_PAGE = 0x28, SL_ROW = 0x60,                     /* pointers: page record, scores of the query row */
  SL_VSUMS = 0xe0, SL_SUMS = 0x178, SL_MAXES = 0x68, /* pointers into the results: V sums, sums, maxima */
  SL_MAX = 0x80, SL_SCALE = 0x2c0,                   /* maximum of the query row; 64 bytes: the scale factor */
  SL_VALID = 0xb0,                                   /* 1 when the results hold earlier visits */
  SL_CORR = 0x70,   /* factor for the earlier results; in the first visit of a group: pointer to the row of W */
  SL_T40 = 0x40, SL_T200 = 0x200, SL_T240 = 0x240    /* three values that tron saves before the lookup call */
};
#define SLOT(type, off) (*(type volatile *)(slot + (off))) /* volatile: every use is one real load or store */
/* The compiler finishes all stores before this line and makes later loads after it. It adds no instruction. */
#define ORDER() __asm__ volatile("" ::: "memory")
/* One 64-byte load of bf16 numbers into the new variable x. */
#define LD(x, p) const __m512bh x = (__m512bh)_mm512_load_si512(p); ORDER()

/* The two records that tron reads to find the rows of a page. The pad fields keep tron's field offsets. */
typedef struct {
  uint64_t npages; char p0[0x40]; uint64_t alt; uint8_t skew; char p1[0x1f]; const char *first_page;
  char p2[0x10]; uint64_t count, first; const char *base; uint64_t stride; const uint64_t *table; char p3[8];
  uint64_t closed;
} book_t;
typedef struct { const book_t *book; uint32_t first_row, rows; char pad[48]; } page_t;
_Static_assert(sizeof(page_t) == 64 && offsetof(book_t, alt) == 0x48 && offsetof(book_t, closed) == 0xb8, "layout");

static __thread char pool[PAGE + 3 * WIN] __attribute__((aligned(64))); /* room for the slots, S, Q and W */

/* Lab copy load4: the extra arrays. 9 pages, so that the thread-local storage grows by a whole number of pages
 * and the stack keeps its place inside its memory pages. The arrays start at the first page boundary inside. */
enum { EXTRA_MAX = 8 };
static __thread char xpool[(EXTRA_MAX + 1) * PAGE] __attribute__((aligned(64)));
static int g_extra; /* KV_EXTRA: number of extra arrays in use */
/* One byte load per line of the extra arrays in use: 64 * g_extra loads. The lines stay in the first-level cache. */
static __attribute__((noinline)) void touch_extra(const volatile unsigned char *x) {
  const int n = g_extra * (PAGE / 64);
  unsigned s0 = 0, s1 = 0, s2 = 0, s3 = 0;
  for (int j = 0; j < n; j += 4) {
    s0 += x[64 * j]; s1 += x[64 * (j + 1)]; s2 += x[64 * (j + 2)]; s3 += x[64 * (j + 3)];
  }
  __asm__ volatile("" : : "r"(s0), "r"(s1), "r"(s2), "r"(s3));
}

typedef struct {
  int cpu;
  char *kv, *res, *rec; /* K and V rows; results: V sums +0, sums +0x4000, maxima +0x4100; page of records */
  __m512i *qsrc;        /* the 16 query rows */
  size_t pos;
  uint64_t rows, soft;  /* ticks of the last batch: prepare and row loop, softmax step */
  double check;         /* check sum over the results of the last batch */
  uintptr_t a_pool, a_frame; /* lab copy load6: address of the thread-local pool; stack pointer in note_addresses() */
} __attribute__((aligned(128))) worker_t; /* lab copy load2: every record has its own two cache lines */
_Static_assert(sizeof(worker_t) == 128, "one record = two cache lines of its own");

static worker_t *g_w;
static int g_threads, g_prefetch;
static _Atomic int g_epoch, g_done, g_w_off; /* g_w_off < 0 ends the threads */
/* Lab copy kvmini4_pt: ticks per thread, summed over the measured batches. [thread][slow, fast][row loop, softmax]. */
static double g_pt[1024][2][2];
static int g_pt_on, g_pt_which;

/* Address inside the window whose low 12 bits equal off. */
static void *place(char *win, int off) {
  uintptr_t b = (uintptr_t)win;
  return (void *)(b + (((uintptr_t)off - (b & (PAGE - 1))) & (PAGE - 1)));
}

static __attribute__((noinline, cold, noreturn)) void fail(void) {
  fputs("kvmini4: a check of the page records failed\n", stderr);
  exit(3);
}

static inline __attribute__((always_inline)) __m512 exp512(__m512 x) { /* exp in the form of tron's kernel */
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
  r = _mm512_fmadd_ps(r2, t, _mm512_add_ps(r, _mm512_set1_ps(1.0f)));
  return _mm512_maskz_scalef_ps(keep, r, n);
}

/* tron's lookup: from the number of a page to the place of its block. It writes 3 words through 'out'. */
static __attribute__((noinline)) void lookup(volatile uint64_t *out, const volatile book_t *book, uint64_t n) {
  volatile uint64_t keep = n; /* one store and one load in the stack frame of this function, as in tron */
  const char *base = book->base;
  const uint64_t stride = book->stride;
  const volatile uint64_t *table = book->table;
  const uint64_t entry = table[n & 63] + (keep & ~(uint64_t)63);
  out[0] = (uint64_t)(uintptr_t)base;
  out[1] = stride;
  out[2] = entry;
}

static __attribute__((noinline)) void batch(worker_t *w, int w_off) {
  float *S = place(pool + PAGE + 0 * WIN, S_OFF);
  __m512i *Q = place(pool + PAGE + 1 * WIN, S_OFF);
  float *W = place(pool + PAGE + 2 * WIN, w_off);
  char *slot = (char *)S - SL_SIZE;
  const volatile unsigned char *X = place(xpool, 0); /* lab copy load4: the extra arrays, page aligned */
  const int extra = g_extra;
  const __m512 ninf = _mm512_set1_ps(-INFINITY);
  const __m512i hi16 = _mm512_set1_epi32((int)0xffff0000);
  uint64_t rows = 0, soft = 0;
  double check = 0;
  SLOT(char *, SL_PAGE) = w->rec + 320;     SLOT(char *, SL_VSUMS) = w->res;
  SLOT(char *, SL_SUMS) = w->res + 0x4000;  SLOT(char *, SL_MAXES) = w->res + 0x4100;
  for (int v = 0; v < VISITS; v++) {
    const uint64_t blk = w->pos;
    const char *K = w->kv + blk * KV;
    w->pos = (w->pos + JUMP) % BLOCKS;
    uint64_t t0 = __rdtsc();
    /* 0. Prepare. tron sets these slots for every page. The first visit of every 8 starts new results. The 7
     *    visits after it add to them (in tron: the pages of one call of the kernel). */
    SLOT(uint64_t, SL_HEAD) = 4096;          SLOT(uint64_t, SL_MAX) = 0;
    SLOT(uint64_t, SL_CORR) = ~(uint64_t)0;  SLOT(uint64_t, SL_BLOCK) = blk;
    SLOT(uint64_t, SL_KVHEAD) = 0;           SLOT(uint8_t, SL_VALID) = (v % 8) != 0;
    SLOT(__m512, SL_SCALE) = _mm512_set1_ps(0.08838834764f); /* 1 / sqrt(128) */
    for (int j = 0; j < HEADS * TOK; j += 16) _mm512_store_ps(S + j, ninf);
    for (int j = 0; j < HEADS * 4; j++) _mm512_store_si512(Q + j, _mm512_load_si512(w->qsrc + j));
    /* 1. The row loop: 16 dot products per K row, one float store into S each. It never touches W. The loads
     *    keep the order of kvhello level 4: Q line 0, K line 0, Q 1, K 1, Q 2, Q 3, K 2, K 3. */
    for (int i = 0; i < TOK; i++) {
      const char *k = K + (size_t)i * ROW;
      if (extra && (i & 15) == 0) touch_extra(X); /* lab copy load4 */
      if (g_prefetch)
        for (int c = 0; c < ROW; c += 64) _mm_prefetch(k + (size_t)g_prefetch * ROW + c, _MM_HINT_T0);
      for (int o = 0; o < HEADS; o++) {
        const __m512i *q = Q + o * 4;
        LD(q0, q + 0); LD(k0, k + 0); LD(q1, q + 1); LD(k1, k + 64);
        LD(q2, q + 2); LD(q3, q + 3); LD(k2, k + 128); LD(k3, k + 192);
        __m512 a = _mm512_dpbf16_ps(_mm512_setzero_ps(), q0, k0), b = _mm512_dpbf16_ps(_mm512_setzero_ps(), q1, k1);
        a = _mm512_dpbf16_ps(a, q2, k2);
        b = _mm512_dpbf16_ps(b, q3, k3);
        S[o * TOK + i] = _mm512_reduce_add_ps(_mm512_add_ps(a, b));
      }
    }
    uint64_t t1 = __rdtsc();
    /* 2. The softmax step, once per query row h. s = its 64 scores in S, o = its row of W, rb = its results. */
    for (uint64_t h = 0; h < HEADS; h++) {
      if (extra) touch_extra(X); /* lab copy load4 */
      const uint64_t kvh = SLOT(uint64_t, SL_KVHEAD), rb = kvh * HEADS + h;
      const float *s = S + h * TOK;
      float *o = W + h * TOK;
      /* 2a. Scale: load a line of S, multiply, store the line into W. 4 lines of 16 scores. */
      const __m512 sc = SLOT(__m512, SL_SCALE);
      const __m512 x0 = _mm512_mul_ps(sc, _mm512_load_ps(s + 0));  _mm512_store_ps(o + 0, x0);  ORDER();
      const __m512 x1 = _mm512_mul_ps(sc, _mm512_load_ps(s + 16)); _mm512_store_ps(o + 16, x1); ORDER();
      const __m512 x2 = _mm512_mul_ps(sc, _mm512_load_ps(s + 32)); _mm512_store_ps(o + 32, x2); ORDER();
      const __m512 x3 = _mm512_mul_ps(sc, _mm512_load_ps(s + 48)); _mm512_store_ps(o + 48, x3); ORDER();
      /* 2b. Maximum (also over the earlier visits of the group), then exp: the second store of every line. */
      float m = _mm512_reduce_max_ps(
          _mm512_max_ps(_mm512_max_ps(x2, _mm512_max_ps(x0, ninf)), _mm512_max_ps(x3, _mm512_max_ps(x1, ninf))));
      const int valid = SLOT(uint8_t, SL_VALID) != 0;
      SLOT(uint64_t, SL_HEAD) = h;
      float mprev = 0, corr = 1;
      if (valid) {
        SLOT(const float *, SL_ROW) = s;
        mprev = SLOT(const float *, SL_MAXES)[rb];
        if (mprev > m) m = mprev;
      }
      const __m512 mm = _mm512_set1_ps(m);
      _mm512_store_ps(o + 0, exp512(_mm512_sub_ps(x0, mm)));  ORDER();
      _mm512_store_ps(o + 16, exp512(_mm512_sub_ps(x1, mm))); ORDER();
      _mm512_store_ps(o + 32, exp512(_mm512_sub_ps(x2, mm))); ORDER();
      _mm512_store_ps(o + 48, exp512(_mm512_sub_ps(x3, mm))); ORDER();
      SLOT(__m128, SL_MAX) = _mm_set_ss(m);
      if (valid) corr = expf(mprev - m); /* the earlier results shrink by this factor when the maximum grew */
      /* 2c. Where are the V rows? tron reads its page record and its book, checks them, and calls the lookup.
       *     The answer (3 words) is written over the first 24 bytes of Q, as in tron's compiled kernel. */
      const volatile page_t *page = SLOT(const volatile page_t *, SL_PAGE);
      const volatile book_t *book = page->book;
      const uint64_t idx = (uint64_t)((const char *)page - book->first_page) >> 6;
      const uint64_t blk2 = SLOT(uint64_t, SL_BLOCK);
      SLOT(uint64_t, SL_T200) = blk2;  SLOT(uint64_t, SL_T240) = kvh;  SLOT(uint64_t, SL_T40) = idx;
      if (book->closed != 0 || book->npages <= idx || kvh >= 2) fail();
      volatile uint64_t *out = (volatile uint64_t *)Q;
      out[0] = blk2;
      const uint64_t count = book->count, first = book->first, skew = book->skew;
      if (blk2 < first || blk2 >= count - skew + first) fail();
      const uint64_t alt = book->alt;
      if (valid) SLOT(__m128, SL_CORR) = _mm_set_ss(corr);
      else SLOT(const float *, SL_CORR) = o;
      lookup(out, book, alt ? alt : blk2 - first);
      const char *base = (const char *)(uintptr_t)out[0];
      if (!base) fail();
      const volatile page_t *page2 = SLOT(const volatile page_t *, SL_PAGE);
      const uint64_t ntok = ((uint64_t)page2->rows + 1) & 0x1fffffffeull, entry = out[2];
      const char *V = base + ((kvh * out[1] + entry) << 15) + KBYTES;
      if (valid) (void)SLOT(const float *, SL_ROW); /* tron loads this pointer again here */
      /* 2d. Weighted sums over the V rows. The V rows of two tokens lie interleaved in 512 bytes (8 lines). Their
       *     two weights are read back from W (4 bytes each) and packed as pairs of bf16. t0 to t7 are the 128
       *     sums of the query row. They must stay in registers (see the head of the file). */
      __m512 t0 = _mm512_setzero_ps(), t1 = t0, t2 = t0, t3 = t0, t4 = t0, t5 = t0, t6 = t0, t7 = t0;
      for (uint64_t i = 0; i < ntok; i += 2) {
        __m512i lo = _mm512_broadcastd_epi32(_mm_srli_epi32(_mm_castps_si128(_mm_load_ss(o + i)), 16)); ORDER();
        const __m512bh wt = /* weight i in the low half of every 32 bits, weight i + 1 in the high half */
            (__m512bh)_mm512_ternarylogic_epi32(lo, hi16, _mm512_castps_si512(_mm512_set1_ps(o[i + 1])), 0xf8);
        ORDER();
        const char *vr = V + i * ROW;
        LD(v0, vr + 0); LD(v1, vr + 64); LD(v2, vr + 128); LD(v3, vr + 192);
        t0 = _mm512_dpbf16_ps(t0, v0, wt);  t1 = _mm512_dpbf16_ps(t1, v1, wt);
        t2 = _mm512_dpbf16_ps(t2, v2, wt);  t3 = _mm512_dpbf16_ps(t3, v3, wt);
        t4 = _mm512_dpbf16_ps(t4, (__m512bh)_mm512_load_si512(vr + 256), wt); ORDER();
        t5 = _mm512_dpbf16_ps(t5, (__m512bh)_mm512_load_si512(vr + 320), wt); ORDER();
        t6 = _mm512_dpbf16_ps(t6, (__m512bh)_mm512_load_si512(vr + 384), wt); ORDER();
        t7 = _mm512_dpbf16_ps(t7, (__m512bh)_mm512_load_si512(vr + 448), wt); ORDER();
      }
      /* 2e. Fold into the results. tron reads these values back from their slots after the call. */
      const uint64_t h2 = SLOT(uint64_t, SL_HEAD);
      const __m128 m16 = SLOT(__m128, SL_MAX);
      const float *e = o;
      if (valid) corr = _mm_cvtss_f32(SLOT(__m128, SL_CORR));
      else e = SLOT(const float *, SL_CORR);
      __m256i *vs = SLOT(__m256i *, SL_VSUMS) + rb * 8; /* the 128 V sums of the row: 8 parts of 32 bytes */
      const __m512 cc = _mm512_set1_ps(corr);
/* OLD: 32 bytes of bf16 -> 16 floats. PUT: 16 floats -> 32 bytes of bf16. ADD: earlier sum * corr + new sum. */
#define OLD(c) _mm512_castsi512_ps(_mm512_slli_epi32(_mm512_cvtepu16_epi32(_mm256_load_si256(vs + (c))), 16))
#define PUT(c, y) do { _mm256_store_si256(vs + (c), (__m256i)_mm512_cvtneps_pbh(y)); ORDER(); } while (0)
#define ADD(c, t) PUT(c, _mm512_fmadd_ps(OLD(c), cc, t))
      if (valid) { ADD(0, t0); ADD(1, t1); ADD(2, t2); ADD(3, t3); ADD(4, t4); ADD(5, t5); ADD(6, t6); ADD(7, t7); }
      else { PUT(0, t0); PUT(1, t1); PUT(2, t2); PUT(3, t3); PUT(4, t4); PUT(5, t5); PUT(6, t6); PUT(7, t7); }
      __m512 a = _mm512_add_ps(_mm512_setzero_ps(), _mm512_load_ps(e + 0)); ORDER(); /* sum of the weights: */
      __m512 b = _mm512_add_ps(_mm512_setzero_ps(), _mm512_load_ps(e + 16)); ORDER(); /* 4 loads of the row of W */
      a = _mm512_add_ps(a, _mm512_load_ps(e + 32)); ORDER();
      b = _mm512_add_ps(b, _mm512_load_ps(e + 48)); ORDER();
      const float sum = _mm512_reduce_add_ps(_mm512_add_ps(b, a));
      float *sums = SLOT(float *, SL_SUMS);
      sums[rb] = valid ? corr * sums[rb] + sum : sum;
      SLOT(float *, SL_MAXES)[rb] = _mm_cvtss_f32(m16);
      h = h2;
    }
    const float *sums = (const float *)(w->res + 0x4000);
    check += sums[0] + sums[HEADS - 1];
    uint64_t t2 = __rdtsc();
    rows += t1 - t0;
    soft += t2 - t1;
  }
  w->rows = rows;  w->soft = soft;  w->check = check;
}

static _Atomic int g_stream_stop, g_stream_ready;
enum { STREAM_BYTES = 48 << 20, STREAM_CHUNK = 1 << 20 };
enum { ST_READ, ST_FILL, ST_NT, ST_COPY, ST_CPLOOP, ST_CPNT, ST_MOVSB, ST_COUNT }; /* lab copy load5: 3 more */
static int g_stream_mode; /* lab copy load3: what a stream thread does (KV_STREAM) */
/* lab copy load3: one record per stream thread, two cache lines of its own. mib = MiB handled so far. */
typedef struct { int cpu; volatile uint64_t mib; } __attribute__((aligned(128))) stream_t;
static stream_t *g_s;
/* A stream thread: its own 48 MiB, written once, then handled again and again until the lab threads are done. */
static void *stream_thread(void *arg) {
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
      } else { /* the copy modes: MiB c of the first half goes to MiB c of the second half */
        if (c >= n / 2) break;
        const uint64_t *src = p;
        uint64_t *dst = p + n / 2;
        if (g_stream_mode == ST_COPY) { /* the compiler turns this loop into one call of memcpy for 1 MiB */
          for (size_t i = 0; i < cn; i += 8) _mm512_store_si512((void *)(dst + i), _mm512_load_si512((const void *)(src + i)));
        } else if (g_stream_mode == ST_CPLOOP) { /* lab copy load5: the same loop; the empty asm statement keeps it a loop */
          for (size_t i = 0; i < cn; i += 8) {
            _mm512_store_si512((void *)(dst + i), _mm512_load_si512((const void *)(src + i)));
            __asm__ volatile("");
          }
        } else if (g_stream_mode == ST_CPNT) { /* lab copy load5: load, then a non-temporal store */
          for (size_t i = 0; i < cn; i += 8) _mm512_stream_si512((void *)(dst + i), _mm512_load_si512((const void *)(src + i)));
        } else { /* lab copy load5, ST_MOVSB: one rep movsb for 1 MiB */
          void *d = dst;
          const void *q = src;
          size_t len = STREAM_CHUNK;
          __asm__ volatile("rep movsb" : "+D"(d), "+S"(q), "+c"(len) : : "memory");
        }
      }
      st->mib++;
    }
  __asm__ volatile("" : : "r"(sum));
  return NULL;
}

/* Lab copy load6: a function of its own, so that worker() keeps the stack frame that it has in load5. Its
 * section lies in front of main, away from the lab functions. (Not the attribute "cold": the compiler would
 * then take worker() and batch() for rarely used code and compile them for size.) */
static __attribute__((noinline, section(".text.unlikely"))) void note_addresses(worker_t *w) {
  w->a_pool = (uintptr_t)pool;
  __asm__ volatile("mov %%rsp, %0" : "=r"(w->a_frame)); /* stack pointer here: 8 bytes below the one of worker() */
}

/* Lab copy load6: filler (never called). With it every lab function (batch, lookup, run, worker, touch_extra,
 * stream_thread) lies exactly 4,096 bytes above its address in kvmini4.load5, so the code keeps its place inside
 * a 4 KiB page and inside a cache line. Check with nm after a build. */
static __attribute__((noinline, used, section(".text.unlikely"))) void lab6_filler(void) { __asm__(".fill LAB6_FILL, 1, 0x90"); }
/* The same for the constants that batch() reads: the new text strings of this copy moved them by 448 bytes. This
 * read-only filler moves them on to 2 * 4,096 bytes above their address in kvmini4.load5. Check with objdump. */
static const char lab6_rofill[LAB6_ROFILL] __attribute__((used)) = {1};

static void *worker(void *arg) {
  worker_t *w = arg;
  cpu_set_t cs;
  CPU_ZERO(&cs);
  CPU_SET(w->cpu, &cs);
  if (pthread_setaffinity_np(pthread_self(), sizeof cs, &cs)) exit(2);
  memset(pool, 0, sizeof pool);
  memset(xpool, 1, sizeof xpool); /* lab copy load4 */
  note_addresses(w); /* lab copy load6: for the address lines at the end */
  uint64_t x = 0x9e3779b97f4a7c15ull + 0x1234567ull * (uint64_t)(w - g_w + 1);
  uint16_t *p = (uint16_t *)w->kv; /* first touch on this CPU: bf16 values in (-1, 1) */
  for (size_t i = 0; i < (size_t)BLOCKS * KV / 2 + HEADS * ROW / 2; i++) {
    x ^= x << 13; x ^= x >> 7; x ^= x << 17;
    float f = (float)((int64_t)(x >> 40) - (1 << 23)) / (float)(1 << 23);
    uint32_t u;
    memcpy(&u, &f, 4);
    if (i < (size_t)BLOCKS * KV / 2) p[i] = (uint16_t)(u >> 16);
    else ((uint16_t *)w->qsrc)[i - (size_t)BLOCKS * KV / 2] = (uint16_t)(u >> 16);
  }
  memset(w->res, 0, 5 * PAGE);
  memset(w->rec, 0, PAGE); /* the records: book at +0, page record at +320, table of the lookup at +2,944 */
  book_t *book = (book_t *)w->rec;
  page_t *page = (page_t *)(w->rec + 320);
  uint64_t *table = (uint64_t *)(w->rec + 2944);
  for (int i = 0; i < 64; i++) table[i] = (uint64_t)i;
  *book = (book_t){.npages = 16, .first_page = w->rec + 256, .count = BLOCKS, .base = w->kv, .table = table};
  *page = (page_t){.book = book, .rows = TOK};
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

static void run(int w_off, double *rows, double *soft) { /* one batch on all threads; ticks per visit */
  while (atomic_load(&g_done) < g_threads) _mm_pause();
  atomic_store(&g_done, 0);
  atomic_store(&g_w_off, w_off);
  atomic_fetch_add(&g_epoch, 1);
  while (atomic_load(&g_done) < g_threads) _mm_pause();
  uint64_t a = 0, b = 0;
  for (int i = 0; i < g_threads; i++) {
    a += g_w[i].rows; b += g_w[i].soft;
    if (g_pt_on) { g_pt[i][g_pt_which][0] += (double)g_w[i].rows; g_pt[i][g_pt_which][1] += (double)g_w[i].soft; }
  }
  *rows = (double)a / g_threads / VISITS;
  *soft = (double)b / g_threads / VISITS;
}

int main(int argc, char **argv) {
  if (argc < 3) { fprintf(stderr, "usage: [KV_STREAM=read|fill|nt|copy|cploop|cpnt|movsb] [KV_EXTRA=0..8] [KV_QSRC=-1|0..4032] kvmini4.load6 LAB-CPU-LIST STREAM-CPU-LIST [SLOW-W [FAST-W [PREFETCH-ROWS [MEMORY-ORDER]]]]\n"); return 2; }
  int scpus[1024], sn = 0; /* the stream threads */
  if (strcmp(argv[2], "-"))
    for (char *tok = strtok(argv[2], ","); tok; tok = strtok(NULL, ",")) {
      int a, b;
      if (sscanf(tok, "%d-%d", &a, &b) != 2) b = a = atoi(tok);
      for (int c = a; c <= b && sn < 1024; c++) scpus[sn++] = c;
    }
  const char *smode = getenv("KV_STREAM"); /* lab copy load3 */
  if (!smode) smode = "read";
  static const char *const names[] = {"read", "fill", "nt", "copy", "cploop", "cpnt", "movsb"};
  for (g_stream_mode = 0; g_stream_mode < ST_COUNT && strcmp(smode, names[g_stream_mode]); g_stream_mode++) {}
  if (g_stream_mode == ST_COUNT) { fprintf(stderr, "KV_STREAM must be read, fill, nt, copy, cploop, cpnt or movsb\n"); return 2; }
  const char *xs = getenv("KV_EXTRA"); /* lab copy load4 */
  g_extra = xs ? atoi(xs) : 0;
  if (g_extra < 0 || g_extra > EXTRA_MAX) { fprintf(stderr, "KV_EXTRA must be 0 to %d\n", EXTRA_MAX); return 2; }
  const char *qs = getenv("KV_QSRC"); /* lab copy load6: place of the query row source inside its 4 KiB page */
  const int g_qsrc_off = qs ? atoi(qs) : -1; /* -1 = where malloc puts it */
  if (g_qsrc_off < -1 || g_qsrc_off > PAGE - 64 || (g_qsrc_off > 0 && g_qsrc_off % 64)) {
    fprintf(stderr, "KV_QSRC must be -1 (malloc decides) or a multiple of 64 from 0 to %d\n", PAGE - 64);
    return 2;
  }
  if (posix_memalign((void **)&g_s, 128, (size_t)(sn + 1) * sizeof *g_s)) return 2;
  memset(g_s, 0, (size_t)(sn + 1) * sizeof *g_s);
  for (int i = 0; i < sn; i++) {
    pthread_t th;
    g_s[i].cpu = scpus[i];
    if (pthread_create(&th, NULL, stream_thread, &g_s[i])) return 2;
  }
  while (atomic_load(&g_stream_ready) < sn) usleep(1000);
  argv[2] = argv[1];  argv++;  argc--; /* from here on the arguments are those of kvmini4 */
  int cpus[1024], n = 0;
  for (char *tok = strtok(argv[1], ","); tok; tok = strtok(NULL, ",")) {
    int a, b;
    if (sscanf(tok, "%d-%d", &a, &b) != 2) b = a = atoi(tok);
    for (int c = a; c <= b && n < 1024; c++) cpus[n++] = c;
  }
  const int off[2] = {argc > 2 ? atoi(argv[2]) : 64, argc > 3 ? atoi(argv[3]) : 1088};
  g_prefetch = argc > 4 ? atoi(argv[4]) : 0;
  const int memrev = argc > 5 ? atoi(argv[5]) : 0; /* lab switch: 1 = thread i gets the memory slice n-1-i */
  g_threads = n;
  size_t bytes = (size_t)n * BLOCKS * KV, gb = (bytes + (1ull << 30) - 1) >> 30 << 30;
  char *kv = mmap(NULL, gb, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_HUGETLB | (30 << 26), -1, 0);
  const char *kind = "1 GiB pages";
  if (kv == MAP_FAILED) { /* no 1 GiB pages: plain memory, with transparent huge pages if the system gives them */
    kv = mmap(NULL, gb, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (kv == MAP_FAILED) { perror("mmap"); return 2; }
    madvise(kv, gb, MADV_HUGEPAGE);
    kind = "plain memory (transparent huge pages if enabled)";
    fprintf(stderr, "kvmini4: no 1 GiB pages. The effect was seen only with the K and V rows on 1 GiB pages.\n");
  }
  if (posix_memalign((void **)&g_w, 128, (size_t)n * sizeof *g_w)) return 2; /* lab copy load2: aligned records */
  memset(g_w, 0, (size_t)n * sizeof *g_w);
  for (int i = 0; i < n; i++) {
    g_w[i].cpu = cpus[i];
    g_w[i].kv = kv + (size_t)(memrev ? n - 1 - i : i) * BLOCKS * KV;
    if (g_qsrc_off < 0) { /* as before: 64-byte aligned, the place inside the page follows from the heap state */
      if (posix_memalign((void **)&g_w[i].qsrc, 64, HEADS * ROW)) return 2;
    } else { /* lab copy load6: two pages, the 4 KiB of query rows start at the asked place of the first page */
      char *q2;
      if (posix_memalign((void **)&q2, PAGE, 2 * PAGE)) return 2;
      g_w[i].qsrc = (__m512i *)(q2 + g_qsrc_off);
    }
    if (posix_memalign((void **)&g_w[i].res, PAGE, 5 * PAGE) || posix_memalign((void **)&g_w[i].rec, PAGE, PAGE)) return 2;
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
  double sum[2][2] = {{0, 0}, {0, 0}}, d1 = 0, d2 = 0, check = 0;
  static uint64_t mib0[1024]; /* lab copy load3: stream counters at the start of the measured rounds */
  struct timespec tm0, tm1;
  for (int i = 0; i < sn; i++) mib0[i] = g_s[i].mib;
  clock_gettime(CLOCK_MONOTONIC, &tm0);
  for (int round = 0; round < ROUNDS; round++) {
    double v[2][2] = {{0, 0}, {0, 0}};
    static const int order[4] = {0, 1, 1, 0}; /* slow, fast, fast, slow */
    for (int i = 0; i < 4; i++) {
      g_pt_on = 1;  g_pt_which = order[i];
      run(off[order[i]], &r, &s);
      v[order[i]][0] += r / 2;
      v[order[i]][1] += s / 2;
    }
    for (int a = 0; a < 2; a++) for (int b = 0; b < 2; b++) sum[a][b] += v[a][b];
    double d = (v[0][0] + v[0][1]) - (v[1][0] + v[1][1]);
    d1 += d;
    d2 += d * d;
  }
  clock_gettime(CLOCK_MONOTONIC, &tm1);
  static double srate[1024]; /* GB/s (1e9 bytes) handled per stream thread during the measured rounds */
  const double tsec = (tm1.tv_sec - tm0.tv_sec) + 1e-9 * (tm1.tv_nsec - tm0.tv_nsec);
  for (int i = 0; i < sn; i++) srate[i] = (double)(g_s[i].mib - mib0[i]) * 1048576.0 / 1e9 / tsec;
  for (int i = 0; i < n; i++) check += g_w[i].check;
  atomic_store(&g_w_off, -1);
  atomic_fetch_add(&g_epoch, 1);
  double mean = d1 / ROUNDS, sd = sqrt((d2 - ROUNDS * mean * mean) / (ROUNDS - 1)), ns = tick_ns / ROUNDS;
  double fast = (sum[1][0] + sum[1][1]) * ns;
  printf("kvmini4: %d threads, %s, S and Q at offset %d, prefetch request %d rows ahead, check sum %.6g\n", n, kind,
      S_OFF, g_prefetch, check);
  printf("%-28s %12s %12s %12s\n", "ns per visit", "row loop", "softmax+V", "visit");
  printf("W at offset %4d (slow?)     %12.1f %12.1f %12.1f\n", off[0], sum[0][0] * ns, sum[0][1] * ns, (sum[0][0] + sum[0][1]) * ns);
  printf("W at offset %4d (fast?)     %12.1f %12.1f %12.1f\n", off[1], sum[1][0] * ns, sum[1][1] * ns, fast);
  printf("difference of the visit time: %+.1f ns = %+.2f %% (standard error %.2f %%, %d rounds)\n", mean * tick_ns,
      100 * mean * tick_ns / fast, 100 * sd / sqrt(ROUNDS) * tick_ns / fast, ROUNDS);
  const double k = tick_ns / (2.0 * ROUNDS) / VISITS; /* 2 batches per setting and round */
  atomic_store(&g_stream_stop, 1);
  printf("stream threads: %d (48 MiB each, mode %s)\n", sn, smode);
  printf("extra arrays kept in the first-level cache: %d (KV_EXTRA)\n", g_extra);
  if (sn) { /* rate per stream thread; line transfers per handled line: read 1, fill 2, nt 1, cploop 3, cpnt 2;
             * lab copy load5: 0 = not known (copy: the C library chooses the code; movsb: the CPU chooses it) */
    static const int xfer[] = {1, 2, 1, 0, 3, 2, 0};
    double tot = 0, lo = srate[0], hi = srate[0];
    for (int i = 0; i < sn; i++) { tot += srate[i]; if (srate[i] < lo) lo = srate[i]; if (srate[i] > hi) hi = srate[i]; }
    printf("stream rate over %.2f s: mean %.2f GB/s per thread (lowest %.2f, highest %.2f), total %.1f GB/s handled, ",
        tsec, tot / sn, lo, hi, tot);
    if (xfer[g_stream_mode])
      printf("%d line transfers per handled line, so %.1f GB/s on the memory path if no line stays in a cache\n",
          xfer[g_stream_mode], tot * xfer[g_stream_mode]);
    else
      printf("line transfers per handled line not known in this mode (%s)\n",
          g_stream_mode == ST_COPY ? "the C library memcpy chooses the copy code" : "rep movsb: the CPU chooses the copy code");
    printf("stream rate per thread, GB/s (cpu:rate):");
    for (int i = 0; i < sn; i++) printf(" %d:%.2f", g_s[i].cpu, srate[i]);
    printf("\n");
  }
  printf("per thread, ns per visit: row loop and softmax+V with W at %d, the same with W at %d, visit difference\n", off[0], off[1]);
  for (int i = 0; i < n; i++) {
    const double s0 = g_pt[i][0][0] * k, s1 = g_pt[i][0][1] * k, f0 = g_pt[i][1][0] * k, f1 = g_pt[i][1][1] * k;
    printf("T %3d cpu %3d slice %3d : %8.1f %8.1f : %8.1f %8.1f : %+8.1f ns %+7.2f %%\n", i, cpus[i],
        memrev ? n - 1 - i : i, s0, s1, f0, f1, (s0 + s1) - (f0 + f1), 100 * ((s0 + s1) - (f0 + f1)) / (f0 + f1));
  }
  /* lab copy load6: where the arrays of each thread lie. "in page" = low 12 bits of the address. */
  printf("addresses per thread (KV_QSRC %d): query row source qsrc, its place in its page; results; records; K and V rows; thread-local pool; stack pointer in a function that the thread function calls (8 bytes below the stack pointer of the thread function), its place in its page\n", g_qsrc_off);
  for (int i = 0; i < n; i++)
    printf("A %3d cpu %3d : qsrc %p in page %4lu : res %p rec %p kv %p pool %p : stack %p in page %4lu\n", i, cpus[i],
        (void *)g_w[i].qsrc, (unsigned long)((uintptr_t)g_w[i].qsrc & (PAGE - 1)), (void *)g_w[i].res, (void *)g_w[i].rec,
        (void *)g_w[i].kv, (void *)g_w[i].a_pool, (void *)g_w[i].a_frame, (unsigned long)(g_w[i].a_frame & (PAGE - 1)));
  return 0;
}
