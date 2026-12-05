// pr5666-intel-amd-20261201: where does the C library put the stack of a new thread inside a 4096-byte memory page?
// The program has a thread-local storage (TLS) block of the size that runtron (the command-line tool of tron) has
// in builds M, E and S: 10,384 bytes, aligned to 64. Every thread prints the offset (address modulo 4096) of a
// local array, of its thread pointer (the register fs_base) and of its TLS block.
// The same program file runs on an AMD machine and on an Intel machine. Equal lines mean that the place of the
// thread stacks follows the program file and the C library, and not the CPU.
// Build: gcc -O1 -pthread -o stackpos stackpos.c      Run: ./stackpos [threads]
#define _GNU_SOURCE
#include <asm/prctl.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/syscall.h>
#include <unistd.h>

#define TLS_BYTES 10384
static __thread char tls_block[TLS_BYTES] __attribute__((aligned(64)));

static void *worker(void *arg) {
  volatile char local[256] __attribute__((aligned(64)));
  unsigned long fs = 0;
  syscall(SYS_arch_prctl, ARCH_GET_FS, &fs);
  local[0] = (char)(intptr_t)arg;
  tls_block[0] = local[0];
  printf("thread %2ld: local array at offset %4lu, thread pointer at offset %4lu, TLS block at offset %4lu\n",
         (long)(intptr_t)arg, (unsigned long)((uintptr_t)local & 4095), fs & 4095,
         (unsigned long)((uintptr_t)tls_block & 4095));
  return NULL;
}

int main(int argc, char **argv) {
  int n = argc > 1 ? atoi(argv[1]) : 8;
  if (n < 1 || n > 64) n = 8;
  pthread_t t[64];
  for (long i = 0; i < n; i++) {
    if (pthread_create(&t[i], NULL, worker, (void *)i) != 0) { perror("pthread_create"); return 1; }
    pthread_join(t[i], NULL);            // one after the other: a joined stack is used again by the next thread
  }
  for (long i = 0; i < n; i++)           // and all at the same time: every thread gets a stack of its own
    if (pthread_create(&t[i], NULL, worker, (void *)(100 + i)) != 0) { perror("pthread_create"); return 1; }
  for (long i = 0; i < n; i++) pthread_join(t[i], NULL);
  return 0;
}
