// Probe: lines 25-30 and 80-108 of src/tron/kernels/amx_attn.cpp at tron commit 67a380d9c0 (merge of PR 5022),
// copied by sed without change, plus main(). The copied code is the CPU check of the AMX attention path.
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <unistd.h>
#include <sys/syscall.h>
#ifndef ARCH_REQ_XCOMP_PERM
#define ARCH_REQ_XCOMP_PERM 0x1023
#endif
// XSAVE component number of the AMX tile data (XTILEDATA); the same bit 18
// that available() checks in XCR0.
constexpr unsigned long xfeature_xtiledata = 18;
namespace tron::amx_attn_h128g4 {
namespace {
bool detect_and_request() noexcept {
  // Runtime kill switch for same-binary A/B tests and emergency disable.
  // Exactly "1" disables, the same rule as TRON_NO_RTM.
  const char* off = std::getenv("TRON_AMX_DISABLE");
  if (off != nullptr && std::strcmp(off, "1") == 0) return false;
  unsigned a, b, c, d;
  // CPUID leaf 7.0 EDX: bit 22 AMX-BF16, bit 24 AMX-TILE
  __asm__ volatile("cpuid" : "=a"(a), "=b"(b), "=c"(c), "=d"(d) : "a"(7), "c"(0));
  if (!((d >> 22) & 1) || !((d >> 24) & 1)) return false;
  // XCR0 bits 17:18 (OS enabled tile state)
  unsigned xlo, xhi;
  __asm__ volatile("xgetbv" : "=a"(xlo), "=d"(xhi) : "c"(0));
  if ((xlo & (3u << 17)) != (3u << 17)) return false;
  return syscall(SYS_arch_prctl, ARCH_REQ_XCOMP_PERM, xfeature_xtiledata) == 0;
}

}  // namespace

bool available() noexcept {
  // available() is called on every dispatch, but the probe deliberately runs
  // once and the result stays constant for the process lifetime: CPUID and
  // XCR0 are hardware and boot state, the arch_prctl grant is per process,
  // and TRON_AMX_DISABLE is read once, at that first call. The disable switch
  // therefore selects the behavior of a whole run (same-binary A/B = run the
  // binary twice with different environments), never mid-flight. See Note
  // [AMX attention dispatch] in amx_attn_iface.hpp.
  static const bool ok = detect_and_request();
  return ok;
}
}  // namespace tron::amx_attn_h128g4
int main() {
  unsigned a, b, c, d;
  __asm__ volatile("cpuid" : "=a"(a), "=b"(b), "=c"(c), "=d"(d) : "a"(7), "c"(0));
  std::printf("CPUID leaf 7.0 EDX: bit 22 (AMX-BF16) = %u, bit 24 (AMX-TILE) = %u, bit 25 (AMX-INT8) = %u\n",
              (d >> 22) & 1, (d >> 24) & 1, (d >> 25) & 1);
  std::printf("tron::amx_attn_h128g4::available() = %s\n", tron::amx_attn_h128g4::available() ? "true" : "false");
  return 0;
}
