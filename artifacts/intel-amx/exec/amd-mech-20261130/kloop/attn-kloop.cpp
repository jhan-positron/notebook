// amd-mech-20261130, step 3 of muse-glimmer/status/PR5666-root-cause.md: a stand-alone copy of the dot-product loop
// of tron's software attention kernel, with every data address under the control of the command line.
//
// Words used here:
//   tron            the inference program under test. This file needs none of its source and no FPGA card.
//   attention kernel  the compiled function apply_page_range of one model shape (h/tron/models/self_attention.hpp,
//                   with apply_page_tok inlined). One call of apply_page_tok is one "visit" here.
//   KV page         a block of 64 stored tokens with their key (K) and value (V) vectors.
//   K row           the key vector of one stored token: 128 bf16 numbers (bf16 = a 16-bit number format, the upper
//                   half of a 32-bit float), 256 bytes, 4 cache lines of 64 bytes.
//   unit            the K block (64 K rows, 16 KiB) and the V block (16 KiB) of one KV page for one key head. tron
//                   keeps them 32 KiB apart, and so does this program.
//   rows (kv_mul)   the number of query heads that share one key head: 16 for Muse Glimmer 30B, 4 for llama-3.1-8b.
//   s_pages         the score array of the kernel: one row of 64 float scores per query head. The kernel keeps it
//                   on the stack. Here it lies in the "frame", at a chosen offset inside a memory page.
//   dot_q           the copy of the query vectors that the dot products read: 256 bytes per query head.
//   frame           a private memory area of this program that takes the place of the stack frame of the kernel.
//   offset          the start address of an array modulo 4,096 (one memory page has 4,096 bytes).
//   visit           the work on one unit: fill s_pages with -infinity, copy the query vectors to dot_q, then for each
//                   of the 64 K rows one dot product per query head with one score write, then (optional) the
//                   softmax step and the weighted sum of the V rows.
//   point           one measurement: a fixed number of visits at one setting. The program prints one line per point.
//
// What is equal to the kernel: the dot product (4 vdpbf16ps with the K row as memory operand, 2 accumulators, the
// same reduction), the order of the passes (16 passes over one K row, then the next row), the 256 bytes between the
// score writes of one token, and the fills at the start of a visit. tools/compare-listing.py checks the compiled
// loop against the listing of the kernel.
// What is not equal: the kernel checks a visibility mask and a sliding window for every token (about 180
// instructions with 10 writes to other stack slots). The softmax step and the V sum of this program are written
// from the source of the kernel and are not its exact code. The option --epilogue switches them on.
//
// Build (the flags of the tron build, clang 19):
//   clang++-19 -O2 -g -DNDEBUG -fno-omit-frame-pointer -msse4.2 -mavx -mbmi2 -mfma -mavx2 -mclflushopt
//     -ftree-vectorize -funroll-loops -O3 -mavx512f -mavx512dq -mavx512bw -mavx512vl -mavx512vbmi2
//     -mavx512vpopcntdq -mavx512vp2intersect -mavx512bf16 -std=gnu++2b -pthread attn-kloop.cpp -o attn-kloop
//
// Output: lines that start with "#" describe the run. One line per point starts with "P":
//   P <thread> <rep> <s_off> <q_off> <visits> <ns per visit> <TSC ticks per visit> <checksum>
// Run "attn-kloop --help" for the options, and "attn-kloop --selftest" for the functional test.

#include <immintrin.h>
#include <pthread.h>
#include <sched.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>

#include <algorithm>
#include <barrier>
#include <cerrno>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <numeric>
#include <random>
#include <string>
#include <thread>
#include <vector>

#ifndef MAP_HUGE_SHIFT
#define MAP_HUGE_SHIFT 26
#endif
#ifndef MAP_HUGE_1GB
#define MAP_HUGE_1GB (30 << MAP_HUGE_SHIFT)
#endif

namespace {

constexpr size_t LINE = 64;
constexpr size_t PAGE = 4096;
constexpr size_t TOKENS = 64;             // stored tokens per KV page
constexpr size_t KROW = 256;              // bytes of one K row
constexpr size_t KBLOCK = TOKENS * KROW;  // 16 KiB
constexpr size_t UNIT = 2 * KBLOCK;       // K block and V block: 32 KiB
constexpr size_t MAX_ROWS = 16;
constexpr size_t FRAME_BYTES = 16 * PAGE;
// Places inside the frame. Page 0 holds the two extra stack slots of --frame-slots. s_pages starts in page 1 and
// dot_q in page 4, each at its offset. With equal offsets the two arrays are a whole number of pages apart, as in
// the kernel of tron main (8,192 bytes there).
constexpr size_t FRAME_S_PAGE = 1;
constexpr size_t FRAME_Q_PAGE = 4;
constexpr size_t FRAME_VSTAR_PAGE = 8;    // the accumulators of --epilogue: 16 rows of 128 floats

enum class PageKind { k4, m2, g1 };
enum class Order { random, sequential };
enum class SLayout { rows, token_line };  // rows = as the kernel. token_line = all scores of one token in one line.

struct Options {
  size_t rows = 16;
  size_t units = 16384;        // 512 MiB of K and V data: far above the L3 cache (32 MiB for 8 cores)
  size_t visits = 20000;       // visits per point
  size_t reps = 5;
  std::vector<int> s_offsets{512, 2304};
  std::vector<int> q_offsets;  // empty = the same as the s offset of the point
  size_t k_shift = 0;          // offset of the K blocks inside their memory page
  PageKind k_page = PageKind::m2;
  PageKind frame_page = PageKind::k4;
  Order order = Order::random;
  SLayout s_layout = SLayout::rows;
  size_t s_stride = 256;       // bytes between the score rows
  int k_prefetch = 0;          // tokens ahead (0 = no prefetch instruction)
  bool k_once = false;         // read the K row once per token into registers
  bool q_in_regs = false;      // rows = 4 only: keep the 4 query vectors in registers, as the llama-3.1-8b kernel does
  bool init = true;            // fill s_pages and copy dot_q at the start of a visit
  bool epilogue = false;
  bool frame_slots = false;    // two more stack slot accesses per token, as the kernel has
  std::vector<int> cpus;       // one CPU per thread
  uint64_t seed = 20261201;
  bool selftest = false;
};

[[noreturn]] void die(const std::string& why) {
  std::fprintf(stderr, "attn-kloop: %s\n", why.c_str());
  std::exit(2);
}

// ---------------------------------------------------------------- memory

struct Mapping {
  uint8_t* base = nullptr;
  size_t bytes = 0;
};

// An anonymous mapping whose start is a multiple of 1 GiB or 2 MiB, on pages of the wanted kind.
Mapping map_area(size_t bytes, PageKind kind) {
  const size_t align = kind == PageKind::g1 ? (size_t(1) << 30) : (size_t(2) << 20);
  const size_t len = (bytes + align - 1) / align * align;
  if (kind == PageKind::g1) {
    void* p = mmap(nullptr, len, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_HUGETLB | MAP_HUGE_1GB, -1, 0);
    if (p == MAP_FAILED) die("no 1 GiB huge pages for " + std::to_string(len >> 30) + " GiB: " + std::strerror(errno));
    return {static_cast<uint8_t*>(p), len};
  }
  void* raw = mmap(nullptr, len + align, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
  if (raw == MAP_FAILED) die(std::string("mmap failed: ") + std::strerror(errno));
  auto* p = reinterpret_cast<uint8_t*>((reinterpret_cast<uintptr_t>(raw) + align - 1) / align * align);
  if (madvise(p, len, kind == PageKind::m2 ? MADV_HUGEPAGE : MADV_NOHUGEPAGE) != 0)
    die(std::string("madvise failed: ") + std::strerror(errno));
  return {p, len};
}

// The page size that the kernel of the machine uses for the area, read from /proc/self/smaps after the first touch:
// "4k", "2m" (transparent huge pages cover the whole area), "mixed" or "1g".
std::string backing_of(const Mapping& m) {
  FILE* f = std::fopen("/proc/self/smaps", "r");
  if (!f) return "unknown";
  char line[512];
  bool inside = false;
  unsigned long long size_kb = 0, huge_kb = 0, kps_kb = 0;
  while (std::fgets(line, sizeof line, f)) {
    unsigned long long lo, hi, v;
    // The first line of a mapping is "<start>-<end> <rights> ...". A field line ("Size: 4 kB") never parses as that.
    if (std::sscanf(line, "%llx-%llx ", &lo, &hi) == 2) {
      inside = lo <= reinterpret_cast<uintptr_t>(m.base) && reinterpret_cast<uintptr_t>(m.base) < hi;
    } else if (inside) {
      if (std::sscanf(line, "Size: %llu kB", &v) == 1) size_kb = v;
      if (std::sscanf(line, "AnonHugePages: %llu kB", &v) == 1) huge_kb = v;
      if (std::sscanf(line, "KernelPageSize: %llu kB", &v) == 1) kps_kb = v;
    }
  }
  std::fclose(f);
  if (kps_kb >= 1048576) return "1g";
  if (huge_kb == 0) return "4k";
  return huge_kb >= m.bytes / 1024 ? "2m" : "mixed(" + std::to_string(huge_kb) + "kB of " + std::to_string(size_kb) + "kB huge)";
}

// ---------------------------------------------------------------- the dot product of the kernel

// tron's reduce_sum for 16 floats (h/tron/simd/fp32.hpp, Note [Fixed-order reduce_sum]): lane i + 8 is added to
// lane i, then lane i + 4, then lane i + 2, then lane 1 to lane 0.
[[gnu::always_inline]] inline float reduce_sum(__m512 x) noexcept {
  const __m256 y = _mm256_add_ps(_mm512_castps512_ps256(x), _mm256_castpd_ps(_mm512_extractf64x4_pd(_mm512_castps_pd(x), 1)));
  const __m128 z = _mm_add_ps(_mm256_castps256_ps128(y), _mm256_extractf128_ps(y, 1));
  const __m128 w = _mm_add_ps(z, _mm_movehl_ps(z, z));
  return _mm_cvtss_f32(_mm_add_ss(w, _mm_movehdup_ps(w)));
}

// tron's dotter<bf16, 128> (h/tron/kernels/dotter.hpp): the query vector as 4 vectors of 32 bf16 numbers.
struct Dotter128 {
  __m512i x01, x23, x45, x67;

  [[gnu::always_inline]] float dot(const __m512i* y) const noexcept {
    const __m512i y01 = _mm512_load_si512(y + 0);
    const __m512i y23 = _mm512_load_si512(y + 1);
    const __m512i y45 = _mm512_load_si512(y + 2);
    const __m512i y67 = _mm512_load_si512(y + 3);
    __m512 sum1 = _mm512_dpbf16_ps(_mm512_setzero_ps(), (__m512bh)x01, (__m512bh)y01);
    __m512 sum2 = _mm512_dpbf16_ps(_mm512_setzero_ps(), (__m512bh)x23, (__m512bh)y23);
    sum1 = _mm512_dpbf16_ps(sum1, (__m512bh)x45, (__m512bh)y45);
    sum2 = _mm512_dpbf16_ps(sum2, (__m512bh)x67, (__m512bh)y67);
    return reduce_sum(_mm512_add_ps(sum1, sum2));
  }
};
static_assert(sizeof(Dotter128) == KROW);

// The settings of one visit that do not change inside a point.
struct VisitSetup {
  float* s;                    // s_pages
  Dotter128* q;                // dot_q
  const __m512i* q_source;     // the query vectors before the copy to dot_q
  float* vstar;                // accumulators of the epilogue
  volatile uint64_t* slot_a;   // --frame-slots: a counter that is read and written once per token
  volatile uint64_t* slot_b;   // --frame-slots: a slot that is written once per token
  size_t s_stride_floats;      // floats between two score rows
  int k_prefetch;
  bool k_once, q_in_regs, init, epilogue, frame_slots;
  SLayout s_layout;
};

// The loop of the kernel for one K row, ROWS passes: the block at +0x19d0 to +0x1a62 of the Muse Glimmer kernel of
// tron main d78690dbf6. The compiler must keep it a loop and must not unroll it, as in the kernel.
// The loop counts in bytes, as the kernel does: one counter is the index of the query vector and of the score.
template <size_t ROWS>
[[gnu::always_inline]] inline void passes_base(const Dotter128* q, const __m512i* krow, float* s_tok) noexcept {
#pragma clang loop unroll(disable) vectorize(disable)
  for (size_t off = 0; off < ROWS * KROW; off += KROW) {
    const auto* qh = reinterpret_cast<const Dotter128*>(reinterpret_cast<const char*>(q) + off);
    *reinterpret_cast<float*>(reinterpret_cast<char*>(s_tok) + off) = qh->dot(krow);
  }
}

// Switch 5 of step 4: another distance between the score rows.
template <size_t ROWS>
[[gnu::always_inline]] inline void passes_stride(const Dotter128* q, const __m512i* krow, float* s_tok, size_t stride_floats) noexcept {
#pragma clang loop unroll(disable) vectorize(disable)
  for (size_t h = 0; h < ROWS; ++h) s_tok[h * stride_floats] = q[h].dot(krow);
}

// Switch 4 of step 4: all scores of one token go to one cache line (s_line points to 16 floats).
template <size_t ROWS>
[[gnu::always_inline]] inline void passes_token_line(const Dotter128* q, const __m512i* krow, float* s_line) noexcept {
#pragma clang loop unroll(disable) vectorize(disable)
  for (size_t h = 0; h < ROWS; ++h) s_line[h] = q[h].dot(krow);
}

// Switch 6 of step 4: the K row is read once per token into 4 registers.
template <size_t ROWS>
[[gnu::always_inline]] inline void passes_k_once(const Dotter128* q, const __m512i* krow, float* s_tok, size_t stride_floats) noexcept {
  const __m512i y01 = _mm512_load_si512(krow + 0), y23 = _mm512_load_si512(krow + 1);
  const __m512i y45 = _mm512_load_si512(krow + 2), y67 = _mm512_load_si512(krow + 3);
#pragma clang loop unroll(disable) vectorize(disable)
  for (size_t h = 0; h < ROWS; ++h) {
    __m512 sum1 = _mm512_dpbf16_ps(_mm512_setzero_ps(), (__m512bh)q[h].x01, (__m512bh)y01);
    __m512 sum2 = _mm512_dpbf16_ps(_mm512_setzero_ps(), (__m512bh)q[h].x23, (__m512bh)y23);
    sum1 = _mm512_dpbf16_ps(sum1, (__m512bh)q[h].x45, (__m512bh)y45);
    sum2 = _mm512_dpbf16_ps(sum2, (__m512bh)q[h].x67, (__m512bh)y67);
    s_tok[h * stride_floats] = reduce_sum(_mm512_add_ps(sum1, sum2));
  }
}

// The llama-3.1-8b kernel (4 rows): the 4 query vectors stay in 16 registers, and the 4 passes are unrolled.
[[gnu::always_inline]] inline void passes_q_in_regs4(const Dotter128& q0, const Dotter128& q1, const Dotter128& q2,
    const Dotter128& q3, const __m512i* krow, float* s_tok) noexcept {
  s_tok[0 * TOKENS] = q0.dot(krow);
  s_tok[1 * TOKENS] = q1.dot(krow);
  s_tok[2 * TOKENS] = q2.dot(krow);
  s_tok[3 * TOKENS] = q3.dot(krow);
}

inline __m512 bf16x16_to_ps(__m256i v) noexcept { return _mm512_castsi512_ps(_mm512_slli_epi32(_mm512_cvtepu16_epi32(v), 16)); }

// exp(x) for x <= 0, as 2^(x * log2(e)) with a polynomial for the fraction. Good to about 1e-6, which is enough here:
// the value is a weight, and the same code runs at every offset.
inline __m512 exp_ps(__m512 x) noexcept {
  const __m512 t = _mm512_mul_ps(x, _mm512_set1_ps(1.44269504088896341f));
  const __m512 n = _mm512_roundscale_ps(t, _MM_FROUND_TO_NEAREST_INT | _MM_FROUND_NO_EXC);
  const __m512 f = _mm512_mul_ps(_mm512_sub_ps(t, n), _mm512_set1_ps(0.693147180559945309f));
  __m512 p = _mm512_set1_ps(1.0f / 720);
  p = _mm512_fmadd_ps(p, f, _mm512_set1_ps(1.0f / 120));
  p = _mm512_fmadd_ps(p, f, _mm512_set1_ps(1.0f / 24));
  p = _mm512_fmadd_ps(p, f, _mm512_set1_ps(1.0f / 6));
  p = _mm512_fmadd_ps(p, f, _mm512_set1_ps(0.5f));
  p = _mm512_fmadd_ps(p, f, _mm512_set1_ps(1.0f));
  p = _mm512_fmadd_ps(p, f, _mm512_set1_ps(1.0f));
  return _mm512_scalef_ps(p, n);
}

// The second half of apply_page_tok, written from its source: per query head scale the scores, take the largest,
// replace each score by exp(score - largest), and add the V rows with these weights to the accumulator of the head.
// It reads the 16 KiB of the V block once per query head. Not the exact code of the kernel.
template <size_t ROWS>
[[gnu::noinline]] void epilogue(const VisitSetup& st, const uint8_t* vblock) noexcept {
  const __m512 scale = _mm512_set1_ps(0.088388347648f);  // 1 / sqrt(128)
  for (size_t h = 0; h < ROWS; ++h) {
    float* row = st.s + h * st.s_stride_floats;
    __m512 r[4];
    for (int c = 0; c < 4; ++c) r[c] = _mm512_mul_ps(_mm512_loadu_ps(row + 16 * c), scale);
    const float m = _mm512_reduce_max_ps(_mm512_max_ps(_mm512_max_ps(r[0], r[1]), _mm512_max_ps(r[2], r[3])));
    const __m512 mm = _mm512_set1_ps(m);
    for (int c = 0; c < 4; ++c) _mm512_storeu_ps(row + 16 * c, exp_ps(_mm512_sub_ps(r[c], mm)));
    __m512 acc[8];
    for (auto& a : acc) a = _mm512_setzero_ps();
    for (size_t i = 0; i < TOKENS; ++i) {
      const __m512 w = _mm512_set1_ps(row[i]);
      const auto* v = reinterpret_cast<const __m256i*>(vblock + i * KROW);
      for (int c = 0; c < 8; ++c) acc[c] = _mm512_fmadd_ps(w, bf16x16_to_ps(_mm256_load_si256(v + c)), acc[c]);
    }
    float* out = st.vstar + h * 128;
    for (int c = 0; c < 8; ++c) _mm512_store_ps(out + 16 * c, acc[c]);
  }
}

// One visit: one call of apply_page_tok for one KV page and one key head, with all 64 stored tokens relevant.
template <size_t ROWS>
[[gnu::noinline]] void visit(const VisitSetup& st, const uint8_t* kblock) noexcept {
  float* const s = st.s;
  Dotter128* const q = st.q;
  if (st.init) {
    // The kernel fills every score row with -infinity, and it builds the 16 dotters from the query vectors.
    const __m512 ninf = _mm512_set1_ps(-INFINITY);
    if (st.s_layout == SLayout::rows) {
      for (size_t h = 0; h < ROWS; ++h)
        for (size_t c = 0; c < 4; ++c) _mm512_store_ps(s + h * st.s_stride_floats + 16 * c, ninf);
    } else {
      for (size_t c = 0; c < ROWS * 4; ++c) _mm512_store_ps(s + 16 * c, ninf);
    }
    for (size_t h = 0; h < ROWS; ++h) {
      q[h].x01 = _mm512_load_si512(st.q_source + 4 * h + 0);
      q[h].x23 = _mm512_load_si512(st.q_source + 4 * h + 1);
      q[h].x45 = _mm512_load_si512(st.q_source + 4 * h + 2);
      q[h].x67 = _mm512_load_si512(st.q_source + 4 * h + 3);
    }
  }
  const bool base = st.s_layout == SLayout::rows && st.s_stride_floats == TOKENS && !st.k_once && !st.q_in_regs;
  if (st.q_in_regs && ROWS == 4) {
    const Dotter128 q0 = q[0], q1 = q[1], q2 = q[2], q3 = q[3];
    for (size_t i = 0; i < TOKENS; ++i) {
      const auto* krow = reinterpret_cast<const __m512i*>(kblock + i * KROW);
      if (st.frame_slots) { *st.slot_a = *st.slot_a + 1; *st.slot_b = i; }
      if (st.k_prefetch) for (size_t l = 0; l < KROW; l += LINE) _mm_prefetch(reinterpret_cast<const char*>(krow) + st.k_prefetch * KROW + l, _MM_HINT_T0);
      passes_q_in_regs4(q0, q1, q2, q3, krow, s + i);
    }
  } else {
    for (size_t i = 0; i < TOKENS; ++i) {
      const auto* krow = reinterpret_cast<const __m512i*>(kblock + i * KROW);
      if (st.frame_slots) { *st.slot_a = *st.slot_a + 1; *st.slot_b = i; }
      if (st.k_prefetch) for (size_t l = 0; l < KROW; l += LINE) _mm_prefetch(reinterpret_cast<const char*>(krow) + st.k_prefetch * KROW + l, _MM_HINT_T0);
      if (base) passes_base<ROWS>(q, krow, s + i);
      else if (st.s_layout == SLayout::token_line) passes_token_line<ROWS>(q, krow, s + i * ROWS);
      else if (st.k_once) passes_k_once<ROWS>(q, krow, s + i, st.s_stride_floats);
      else passes_stride<ROWS>(q, krow, s + i, st.s_stride_floats);
    }
  }
  if (st.epilogue) epilogue<ROWS>(st, kblock + KBLOCK);
}

void visit_rows(size_t rows, const VisitSetup& st, const uint8_t* kblock) noexcept {
  switch (rows) {
    case 4: visit<4>(st, kblock); break;
    case 8: visit<8>(st, kblock); break;
    default: visit<16>(st, kblock); break;
  }
}

// The sum of all scores of the last visit: a check that every variant computes the same numbers.
double checksum(const VisitSetup& st, size_t rows) {
  double sum = 0;
  if (st.s_layout == SLayout::rows) {
    for (size_t h = 0; h < rows; ++h)
      for (size_t i = 0; i < TOKENS; ++i) sum += st.s[h * st.s_stride_floats + i];
  } else {
    for (size_t i = 0; i < TOKENS * rows; ++i) sum += st.s[i];
  }
  return sum;
}

// ---------------------------------------------------------------- data

inline uint16_t to_bf16(float f) {
  uint32_t u;
  std::memcpy(&u, &f, 4);
  return static_cast<uint16_t>(u >> 16);
}
inline float from_bf16(uint16_t b) {
  uint32_t u = static_cast<uint32_t>(b) << 16;
  float f;
  std::memcpy(&f, &u, 4);
  return f;
}

// Fill with bf16 numbers between -1 and 1. A cheap generator, 8 bytes at a time: the values only have to be normal
// numbers, and every memory page has to be touched.
void fill_bf16(uint8_t* p, size_t bytes, uint64_t seed) {
  uint64_t x = seed * 0x9E3779B97F4A7C15ull + 1;
  auto* w = reinterpret_cast<uint16_t*>(p);
  for (size_t i = 0; i < bytes / 2; ++i) {
    x ^= x << 13; x ^= x >> 7; x ^= x << 17;
    const float f = static_cast<float>(static_cast<int32_t>(x >> 40) - (1 << 23)) / static_cast<float>(1 << 23);
    w[i] = to_bf16(f);
  }
}

inline uint64_t tsc() noexcept { return __builtin_ia32_rdtsc(); }
inline uint64_t now_ns() noexcept {
  timespec ts;
  clock_gettime(CLOCK_MONOTONIC_RAW, &ts);
  return static_cast<uint64_t>(ts.tv_sec) * 1000000000ull + static_cast<uint64_t>(ts.tv_nsec);
}

// ---------------------------------------------------------------- one thread

struct Point {
  size_t rep;
  int s_off, q_off;
};
struct Result {
  double ns_per_visit = 0, ticks_per_visit = 0, checksum = 0;
};

struct Worker {
  const Options& opt;
  int index;
  Mapping karea, frame;
  std::vector<uint32_t> perm;
  size_t cursor = 0;
  std::unique_ptr<__m512i[]> q_source;
  std::string k_backing, frame_backing;

  Worker(const Options& o, int idx) : opt(o), index(idx), q_source(new __m512i[MAX_ROWS * 4]) {}

  void pin() const {
    if (opt.cpus.empty()) return;
    cpu_set_t set;
    CPU_ZERO(&set);
    CPU_SET(opt.cpus[static_cast<size_t>(index) % opt.cpus.size()], &set);
    if (pthread_setaffinity_np(pthread_self(), sizeof set, &set) != 0) die("cannot pin a thread to CPU " + std::to_string(opt.cpus[static_cast<size_t>(index) % opt.cpus.size()]));
  }

  // Called on the pinned thread, so the memory comes from the NUMA node of its CPU.
  void setup() {
    pin();
    karea = map_area(opt.units * UNIT + PAGE, opt.k_page);
    fill_bf16(karea.base, opt.units * UNIT + PAGE, opt.seed + static_cast<uint64_t>(index));
    frame = map_area(FRAME_BYTES, opt.frame_page);
    std::memset(frame.base, 0, FRAME_BYTES);
    fill_bf16(reinterpret_cast<uint8_t*>(q_source.get()), MAX_ROWS * KROW, opt.seed + 1000 + static_cast<uint64_t>(index));
    perm.resize(opt.units);
    std::iota(perm.begin(), perm.end(), 0u);
    if (opt.order == Order::random) {
      std::mt19937_64 rng(opt.seed + 77 + static_cast<uint64_t>(index));
      std::shuffle(perm.begin(), perm.end(), rng);
    }
    k_backing = backing_of(karea);
    frame_backing = backing_of(frame);
  }

  VisitSetup setup_of(int s_off, int q_off) const {
    VisitSetup st{};
    st.s = reinterpret_cast<float*>(frame.base + FRAME_S_PAGE * PAGE + static_cast<size_t>(s_off));
    st.q = reinterpret_cast<Dotter128*>(frame.base + FRAME_Q_PAGE * PAGE + static_cast<size_t>(q_off));
    st.q_source = q_source.get();
    st.vstar = reinterpret_cast<float*>(frame.base + FRAME_VSTAR_PAGE * PAGE);
    st.slot_a = reinterpret_cast<volatile uint64_t*>(frame.base + 0x48);
    st.slot_b = reinterpret_cast<volatile uint64_t*>(frame.base + 0x100);
    st.s_stride_floats = opt.s_layout == SLayout::rows ? opt.s_stride / 4 : opt.rows;
    st.k_prefetch = opt.k_prefetch;
    st.k_once = opt.k_once;
    st.q_in_regs = opt.q_in_regs;
    st.init = opt.init;
    st.epilogue = opt.epilogue;
    st.frame_slots = opt.frame_slots;
    st.s_layout = opt.s_layout;
    return st;
  }

  Result run_point(const Point& p) {
    const VisitSetup st = setup_of(p.s_off, p.q_off);
    const uint8_t* const k0 = karea.base + opt.k_shift;
    // Without --init nothing writes dot_q inside a visit, so it is filled once here.
    std::memcpy(static_cast<void*>(st.q), q_source.get(), opt.rows * KROW);
    // 64 visits that are not timed. They go to the units that were visited last, so no unit of the timed part is
    // brought into a cache by them.
    for (size_t v = 0; v < 64; ++v) visit_rows(opt.rows, st, k0 + static_cast<size_t>(perm[(cursor + opt.units - 1 - v % opt.units) % opt.units]) * UNIT);
    const uint64_t n0 = now_ns(), t0 = tsc();
    for (size_t v = 0; v < opt.visits; ++v) {
      visit_rows(opt.rows, st, k0 + static_cast<size_t>(perm[cursor]) * UNIT);
      if (++cursor == opt.units) cursor = 0;
    }
    const uint64_t t1 = tsc(), n1 = now_ns();
    Result r;
    r.ns_per_visit = static_cast<double>(n1 - n0) / static_cast<double>(opt.visits);
    r.ticks_per_visit = static_cast<double>(t1 - t0) / static_cast<double>(opt.visits);
    r.checksum = checksum(st, opt.rows);
    return r;
  }
};

// ---------------------------------------------------------------- self test

// The scalar value of one dot product: both vectors converted to float, products added in double.
double scalar_dot(const uint16_t* a, const uint16_t* b) {
  double s = 0;
  for (size_t i = 0; i < 128; ++i) s += static_cast<double>(from_bf16(a[i])) * static_cast<double>(from_bf16(b[i]));
  return s;
}

int selftest() {
  int fails = 0;
  auto check = [&](bool ok, const std::string& what) {
    std::printf("%s %s\n", ok ? "PASS" : "FAIL", what.c_str());
    if (!ok) ++fails;
  };
  Options base;
  base.units = 8;
  base.visits = 16;
  base.k_page = PageKind::k4;
  // 1. Every score of the base variant against the scalar value, at two offsets and with a shifted K block.
  for (size_t rows : {size_t(16), size_t(8), size_t(4)}) {
    for (int s_off : {0, 512, 2304, 4032}) {
      Options o = base;
      o.rows = rows;
      o.k_shift = s_off == 2304 ? 1024 : 0;
      Worker w(o, 0);
      w.setup();
      const VisitSetup st = w.setup_of(s_off, s_off);
      std::memcpy(static_cast<void*>(st.q), w.q_source.get(), rows * KROW);
      const uint8_t* kblock = w.karea.base + o.k_shift + 3 * UNIT;
      visit_rows(rows, st, kblock);
      double worst = 0;
      for (size_t h = 0; h < rows; ++h)
        for (size_t i = 0; i < TOKENS; ++i) {
          const double want = scalar_dot(reinterpret_cast<const uint16_t*>(w.q_source.get()) + h * 128, reinterpret_cast<const uint16_t*>(kblock + i * KROW));
          worst = std::max(worst, std::fabs(want - static_cast<double>(st.s[h * TOKENS + i])));
        }
      check(worst < 2e-4, "rows " + std::to_string(rows) + ", offset " + std::to_string(s_off) + ": every score equals the scalar value (largest difference " + std::to_string(worst) + ")");
    }
  }
  // 2. Every variant gives the checksum of the base variant.
  // The checksum comes from one more visit of unit 0 after the point, so the order of the units does not change it.
  auto sum_of = [&](const Options& o, int s_off) {
    Worker w(o, 0);
    w.setup();
    w.run_point({0, s_off, s_off});
    const VisitSetup st = w.setup_of(s_off, s_off);
    visit_rows(o.rows, st, w.karea.base + o.k_shift);
    return checksum(st, o.rows);
  };
  for (size_t rows : {size_t(16), size_t(4)}) {
    Options o = base;
    o.rows = rows;
    const double want = sum_of(o, 512);
    auto same = [&](const Options& v, int s_off, const std::string& name) {
      const double got = sum_of(v, s_off);
      check(std::fabs(got - want) < 1e-3, "rows " + std::to_string(rows) + ", " + name + ": checksum " + std::to_string(got) + " equals the base checksum " + std::to_string(want));
    };
    same(o, 2304, "offset 2304");
    { Options v = o; v.k_prefetch = 8; same(v, 512, "prefetch 8 tokens ahead"); }
    { Options v = o; v.k_once = true; same(v, 512, "K row read once"); }
    { Options v = o; v.s_stride = 320; same(v, 512, "row distance 320"); }
    { Options v = o; v.s_layout = SLayout::token_line; same(v, 512, "scores of a token in one line"); }
    { Options v = o; v.init = false; same(v, 512, "no fill at the start of a visit"); }
    { Options v = o; v.frame_slots = true; same(v, 512, "two more stack slots"); }
    { Options v = o; v.order = Order::sequential; same(v, 512, "units in sequence"); }
    if (rows == 4) { Options v = o; v.q_in_regs = true; same(v, 512, "query vectors in registers"); }
  }
  // 3. The epilogue: its weights lie between 0 and 1, the largest is 1, and the accumulator is finite.
  {
    Options o = base;
    o.epilogue = true;
    Worker w(o, 0);
    w.setup();
    const VisitSetup st = w.setup_of(512, 512);
    std::memcpy(static_cast<void*>(st.q), w.q_source.get(), o.rows * KROW);
    visit_rows(o.rows, st, w.karea.base);
    bool ok = true;
    for (size_t h = 0; h < o.rows; ++h) {
      float largest = 0;
      for (size_t i = 0; i < TOKENS; ++i) {
        const float e = st.s[h * TOKENS + i];
        ok = ok && e >= 0.0f && e <= 1.00001f;
        largest = std::max(largest, e);
      }
      ok = ok && std::fabs(largest - 1.0f) < 1e-5f;
      for (size_t c = 0; c < 128; ++c) ok = ok && std::isfinite(st.vstar[h * 128 + c]);
    }
    check(ok, "epilogue: weights between 0 and 1, the largest is 1, finite accumulators");
  }
  // 4. exp against the library, for the range of the weights.
  {
    double worst = 0;
    for (float x = -30.0f; x <= 0.0f; x += 0.37f) {
      alignas(64) float out[16];
      _mm512_store_ps(out, exp_ps(_mm512_set1_ps(x)));
      worst = std::max(worst, std::fabs(static_cast<double>(out[0]) - std::exp(static_cast<double>(x))) / std::exp(static_cast<double>(x)));
    }
    check(worst < 1e-5, "exp: relative error below 1e-5 between -30 and 0 (largest " + std::to_string(worst) + ")");
  }
  std::printf(fails == 0 ? "SELFTEST: all passed\n" : "SELFTEST: %d failed\n", fails);
  return fails == 0 ? 0 : 1;
}

// ---------------------------------------------------------------- command line

std::vector<int> int_list(const std::string& text) {
  std::vector<int> out;
  size_t pos = 0;
  while (pos < text.size()) {
    const size_t comma = text.find(',', pos);
    const std::string item = text.substr(pos, comma == std::string::npos ? std::string::npos : comma - pos);
    const size_t colon = item.find(':');
    if (colon == std::string::npos) {
      out.push_back(std::stoi(item));
    } else {  // first:last:step
      const size_t colon2 = item.find(':', colon + 1);
      if (colon2 == std::string::npos) die("a range is first:last:step, got " + item);
      const int first = std::stoi(item.substr(0, colon)), last = std::stoi(item.substr(colon + 1, colon2 - colon - 1)), step = std::stoi(item.substr(colon2 + 1));
      if (step <= 0) die("the step of a range must be positive: " + item);
      for (int v = first; v <= last; v += step) out.push_back(v);
    }
    if (comma == std::string::npos) break;
    pos = comma + 1;
  }
  return out;
}

PageKind page_kind(const std::string& v) {
  if (v == "4k") return PageKind::k4;
  if (v == "2m") return PageKind::m2;
  if (v == "1g") return PageKind::g1;
  die("page size must be 4k, 2m or 1g, got " + v);
}
const char* name_of(PageKind k) { return k == PageKind::k4 ? "4k" : k == PageKind::m2 ? "2m" : "1g"; }

void usage() {
  std::puts(
      "attn-kloop: the dot-product loop of tron's software attention kernel, with every data address chosen here.\n"
      "  --rows N            query heads per key head: 16 (Muse Glimmer, default), 8 or 4 (llama-3.1-8b)\n"
      "  --s-offsets LIST    offsets of the score array s_pages inside a memory page, for example 0:3968:128 or\n"
      "                      512,2304 (multiples of 64, 0 to 4032). One point per offset and repeat.\n"
      "  --q-offsets LIST    offsets of dot_q. Default: the offset of s_pages of the same point. One value: fixed.\n"
      "  --reps N            repeats of the whole offset list, each in a new random order (default 5)\n"
      "  --visits N          visits per point (default 20000; one visit is 64 K rows)\n"
      "  --units N           KV pages of K and V data, 32 KiB each (default 16384 = 512 MiB). 1 = data stays in L1\n"
      "  --k-shift BYTES     offset of the K blocks inside their memory page (multiple of 64, default 0)\n"
      "  --k-page 4k|2m|1g   page size of the K and V data (default 2m). 1g needs free 1 GiB huge pages\n"
      "  --frame-page 4k|2m  page size of the frame with s_pages and dot_q (default 4k, as a thread stack)\n"
      "  --order random|sequential   order of the units (default random)\n"
      "  --k-prefetch N      prefetch instruction for the K row N tokens ahead (default 0 = none)\n"
      "  --k-once            read the K row once per token into registers\n"
      "  --q-in-regs         with --rows 4: keep the query vectors in registers and unroll, as the llama kernel\n"
      "  --s-stride BYTES    distance between the score rows (default 256)\n"
      "  --s-layout rows|token-line   token-line: all scores of one token in one cache line\n"
      "  --no-init           no fill of s_pages and no copy of dot_q at the start of a visit\n"
      "  --epilogue          also the softmax step and the weighted sum of the V rows\n"
      "  --frame-slots       two more stack slot accesses per token\n"
      "  --cpus LIST         one CPU per thread, for example 11 or 11,15,22. Default: one thread, not pinned\n"
      "  --seed N            seed of the data and of the orders\n"
      "  --selftest          functional test, no measurement\n");
}

Options parse(int argc, char** argv) {
  Options o;
  auto need = [&](int& i) -> std::string {
    if (i + 1 >= argc) die(std::string("missing value after ") + argv[i]);
    return argv[++i];
  };
  for (int i = 1; i < argc; ++i) {
    const std::string a = argv[i];
    if (a == "--help" || a == "-h") { usage(); std::exit(0); }
    else if (a == "--selftest") o.selftest = true;
    else if (a == "--rows") o.rows = std::stoul(need(i));
    else if (a == "--s-offsets") o.s_offsets = int_list(need(i));
    else if (a == "--q-offsets") o.q_offsets = int_list(need(i));
    else if (a == "--reps") o.reps = std::stoul(need(i));
    else if (a == "--visits") o.visits = std::stoul(need(i));
    else if (a == "--units") o.units = std::stoul(need(i));
    else if (a == "--k-shift") o.k_shift = std::stoul(need(i));
    else if (a == "--k-page") o.k_page = page_kind(need(i));
    else if (a == "--frame-page") o.frame_page = page_kind(need(i));
    else if (a == "--order") { const std::string v = need(i); if (v == "random") o.order = Order::random; else if (v == "sequential") o.order = Order::sequential; else die("--order random|sequential"); }
    else if (a == "--k-prefetch") o.k_prefetch = std::stoi(need(i));
    else if (a == "--k-once") o.k_once = true;
    else if (a == "--q-in-regs") o.q_in_regs = true;
    else if (a == "--s-stride") o.s_stride = std::stoul(need(i));
    else if (a == "--s-layout") { const std::string v = need(i); if (v == "rows") o.s_layout = SLayout::rows; else if (v == "token-line") o.s_layout = SLayout::token_line; else die("--s-layout rows|token-line"); }
    else if (a == "--no-init") o.init = false;
    else if (a == "--epilogue") o.epilogue = true;
    else if (a == "--frame-slots") o.frame_slots = true;
    else if (a == "--cpus") o.cpus = int_list(need(i));
    else if (a == "--seed") o.seed = std::stoull(need(i));
    else die("unknown option " + a + " (see --help)");
  }
  if (o.rows != 4 && o.rows != 8 && o.rows != 16) die("--rows must be 4, 8 or 16");
  if (o.units == 0 || o.visits == 0 || o.reps == 0) die("--units, --visits and --reps must be above 0");
  if (o.k_shift % LINE != 0 || o.k_shift >= PAGE) die("--k-shift must be a multiple of 64 below 4096");
  if (o.s_stride % LINE != 0 || o.s_stride < KROW || o.s_stride > 512) die("--s-stride must be a multiple of 64 from 256 to 512");
  if (o.frame_page == PageKind::g1) die("--frame-page must be 4k or 2m");
  if (o.q_in_regs && o.rows != 4) die("--q-in-regs needs --rows 4");
  const bool plain_rows = o.s_layout == SLayout::rows && o.s_stride == KROW;
  if (o.q_in_regs && (!plain_rows || o.k_once)) die("--q-in-regs cannot be combined with --s-stride, --s-layout or --k-once");
  if (o.s_layout == SLayout::token_line && (o.k_once || o.epilogue || o.s_stride != KROW)) die("--s-layout token-line cannot be combined with --k-once, --epilogue or --s-stride");
  if (o.k_prefetch < 0 || o.k_prefetch > 64) die("--k-prefetch must be 0 to 64");
  for (const auto* list : {&o.s_offsets, &o.q_offsets})
    for (int v : *list)
      if (v < 0 || v > 4032 || v % 64 != 0) die("an offset must be a multiple of 64 from 0 to 4032, got " + std::to_string(v));
  if (o.s_offsets.empty()) die("--s-offsets is empty");
  if (o.q_offsets.size() > 1 && o.q_offsets.size() != o.s_offsets.size()) die("--q-offsets needs one value, or as many values as --s-offsets");
  return o;
}

}  // namespace

int main(int argc, char** argv) {
  const Options opt = parse(argc, argv);
  if (opt.selftest) return selftest();
  const size_t threads = opt.cpus.empty() ? 1 : opt.cpus.size();

  // The points: every repeat holds every offset once, in a new random order. All threads run the same point at
  // the same time.
  std::vector<Point> points;
  std::mt19937_64 rng(opt.seed);
  for (size_t rep = 0; rep < opt.reps; ++rep) {
    std::vector<size_t> idx(opt.s_offsets.size());
    std::iota(idx.begin(), idx.end(), size_t(0));
    std::shuffle(idx.begin(), idx.end(), rng);
    for (size_t k : idx) {
      const int s_off = opt.s_offsets[k];
      const int q_off = opt.q_offsets.empty() ? s_off : opt.q_offsets.size() == 1 ? opt.q_offsets[0] : opt.q_offsets[k];
      points.push_back({rep, s_off, q_off});
    }
  }

  std::vector<std::unique_ptr<Worker>> workers;
  for (size_t t = 0; t < threads; ++t) workers.push_back(std::make_unique<Worker>(opt, static_cast<int>(t)));
  std::vector<std::vector<Result>> results(threads, std::vector<Result>(points.size()));
  // All threads meet before every point. At that moment the lines of the point before are printed, so a run that is
  // ended early keeps its finished points. The head lines are printed at the first meeting, after the setup.
  size_t meeting = 0;
  auto print_point = [&](size_t p) {
    for (size_t t = 0; t < threads; ++t)
      std::printf("P %zu %zu %d %d %zu %.2f %.2f %.6f\n", t, points[p].rep, points[p].s_off, points[p].q_off, opt.visits,
          results[t][p].ns_per_visit, results[t][p].ticks_per_visit, results[t][p].checksum);
    std::fflush(stdout);
  };
  auto on_meeting = [&]() noexcept {
    if (meeting == 0) {
      std::printf("# attn-kloop rows=%zu units=%zu (%zu MiB) visits=%zu reps=%zu k_shift=%zu k_page=%s frame_page=%s order=%s\n",
          opt.rows, opt.units, opt.units * UNIT >> 20, opt.visits, opt.reps, opt.k_shift, name_of(opt.k_page), name_of(opt.frame_page),
          opt.order == Order::random ? "random" : "sequential");
      std::printf("# k_prefetch=%d k_once=%d q_in_regs=%d s_stride=%zu s_layout=%s init=%d epilogue=%d frame_slots=%d seed=%llu threads=%zu\n",
          opt.k_prefetch, int(opt.k_once), int(opt.q_in_regs), opt.s_stride, opt.s_layout == SLayout::rows ? "rows" : "token-line",
          int(opt.init), int(opt.epilogue), int(opt.frame_slots), static_cast<unsigned long long>(opt.seed), threads);
      for (size_t t = 0; t < threads; ++t)
        std::printf("# thread %zu cpu %d: K data on pages %s at %p, frame on pages %s at %p\n", t,
            opt.cpus.empty() ? -1 : opt.cpus[t], workers[t]->k_backing.c_str(), static_cast<void*>(workers[t]->karea.base),
            workers[t]->frame_backing.c_str(), static_cast<void*>(workers[t]->frame.base));
      std::printf("# columns: P thread rep s_off q_off visits ns_per_visit tsc_ticks_per_visit checksum\n");
      std::fflush(stdout);
    } else {
      print_point(meeting - 1);
    }
    ++meeting;
  };
  std::barrier sync(static_cast<std::ptrdiff_t>(threads), on_meeting);
  std::vector<std::thread> pool;
  for (size_t t = 0; t < threads; ++t) {
    pool.emplace_back([&, t] {
      workers[t]->setup();
      for (size_t p = 0; p < points.size(); ++p) {
        sync.arrive_and_wait();
        results[t][p] = workers[t]->run_point(points[p]);
      }
    });
  }
  for (auto& th : pool) th.join();
  print_point(points.size() - 1);
  return 0;
}
