/* tlsprobe.c: where do the stack frames of a pthread lie inside a 4096-byte memory page?
 * 4 threads with default attributes (as std::thread makes them). Each thread reports:
 *   arr    address of a local array of the thread function
 *   tp     thread pointer (x86-64: the value at fs:0 = address of glibc's struct pthread)
 *   entry  stack pointer at the entry of the thread function (frame address + 8)
 *   top    highest address of the stack mapping (pthread_attr_getstack: address + size)
 * and the distances top - tp (= sizeof(struct pthread) when the top is page aligned) and tp - entry
 * (= static TLS area, rounded up, + the frame of glibc's start_thread + 2 return addresses).
 * TLS_BYTES > 0 gives the program its own thread-local block of that size, aligned to 64 bytes
 * (rinzler of build M: 16497 bytes; runtron: 10384 bytes).
 * Build: gcc -O1 -fno-omit-frame-pointer -pthread [-DTLS_BYTES=n] tlsprobe.c -o tlsprobe */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#ifndef TLS_BYTES
#define TLS_BYTES 0
#endif
#if TLS_BYTES > 0
__thread volatile char tls_block[TLS_BYTES] __attribute__((aligned(64), used));
#endif

struct out {
  uintptr_t arr, tp, entry, top, lo, ret;
  size_t stacksize, guard;
};

static __attribute__((noinline)) void *worker(void *arg) {
  struct out *o = arg;
  volatile char local[64];
  local[0] = 1;
#if TLS_BYTES > 0
  tls_block[0] = local[0];
  tls_block[TLS_BYTES - 1] = local[0];
#endif
  uintptr_t tp;
  __asm__("mov %%fs:0, %0" : "=r"(tp));
  o->arr = (uintptr_t)&local[0];
  o->tp = tp;
  o->entry = (uintptr_t)__builtin_frame_address(0) + 8;
  o->ret = (uintptr_t)__builtin_return_address(0);
  pthread_attr_t a;
  void *sa;
  size_t ss, gs;
  pthread_getattr_np(pthread_self(), &a);
  pthread_attr_getstack(&a, &sa, &ss);
  pthread_attr_getguardsize(&a, &gs);
  pthread_attr_destroy(&a);
  o->lo = (uintptr_t)sa;
  o->stacksize = ss;
  o->guard = gs;
  o->top = (uintptr_t)sa + ss;
  return NULL;
}

int main(void) {
  enum { N = 4 };
  pthread_t t[N];
  struct out o[N];
  const char *tun = getenv("GLIBC_TUNABLES");
  printf("GLIBC_TUNABLES=%s  TLS_BYTES=%d\n", tun ? tun : "(unset)", TLS_BYTES);
  for (int i = 0; i < N; i++) pthread_create(&t[i], NULL, worker, &o[i]);
  for (int i = 0; i < N; i++) pthread_join(t[i], NULL);
  Dl_info di;
  for (int i = 0; i < N; i++) {
    const char *obj = "?";
    uintptr_t rel = 0;
    if (dladdr((void *)o[i].ret, &di) && di.dli_fname) {
      obj = di.dli_fname;
      rel = o[i].ret - (uintptr_t)di.dli_fbase;
    }
    printf("thread %d: arr%%4096=%4lu tp%%4096=%4lu entry%%4096=%4lu top%%4096=%4lu  top-tp=%lu tp-entry=%lu  "
           "stack=%zu guard=%zu  return address %s+0x%lx\n",
           i, o[i].arr % 4096, o[i].tp % 4096, o[i].entry % 4096, o[i].top % 4096, o[i].top - o[i].tp,
           o[i].tp - o[i].entry, o[i].stacksize, o[i].guard, obj, rel);
  }
  return 0;
}
