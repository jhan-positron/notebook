---
name: ptrace-sampler-without-perf
description: "How to read stack pointers and data addresses of a tron engine on a machine without perf access (delphi-3b35, perf_event_paranoid 4): the ptrace tool spsample starts the engine and reads all registers; p-positions.py turns the samples into the offsets of s_pages and dot_q; used 2026-12-01 for rinzler and runtron"
metadata:
  node_type: memory
  type: reference
  originSessionId: bcce4ec2-7119-4cba-beb7-37dbeb925f9a
  modified: 2026-12-01T23:47:33.890Z
---

delphi-3b35 gives the account no `perf` (`kernel.perf_event_paranoid` = 4, no root) and has no gdb. `kernel.yama.ptrace_scope` is 1, so a process may trace its own children. Tool of 2026-12-01, folder `intel-AMX/exec/pr5666-intel-amd-20261201/`:

- `sampler-c/spsample.c` (the copy that ran; sha256 `53dabe3fc8d923c6`; 28 tests in `sampler-c/run-tests.sh`, all pass). `spsample -r -o OUT.tsv -d <first sample, s> -i <ms> -n <count> -m -- <program> <args>` starts the program as its child (PTRACE_SEIZE), stops one thread at a time (est. 9 to 14 us per reading), and writes rip, rsp, fs_base and all general registers per thread and sample. `-m` copies `/proc/<pid>/maps`.
- `sampler/` holds the final form of the tool (spsample.c sha256 `98d92d43e33d581b`, binary `6c9feae0d18f2549`; 59 checks of `run-tests.sh` and 11 of `review-tests.sh` pass; adversarial test and sign-off by two agents on 2026-12-01). It has not run on an engine. Use it for a new run, and copy or build it on the machine first: the copy `scripts-04/spsample` on delphi-3b35 is the earlier build. New in it: a failed register read stops the sampling and no longer ends the program, SIGQUIT, SIGUSR1 and SIGUSR2 are passed on, a reading is stored after the thread runs again, and `-k S` sends SIGKILL S seconds after a passed-on end signal. Same 25 columns.
- Limits from that review: samples of all threads cut the core dump of a crashing program short (not with `-r` in the test). The table writer does not call fsync, so compare the line count of a table with the reading count in the last message of the tool. Put no wrapper script that forks between the tool and the engine. SIGKILL of the tool ends the engine with SIGKILL, so clean up the huge page files and the statistics mount afterwards.
- `l2/l2-run.sh` copies the server log before it stops the server. So the last message of the tool is missing in the copied log of a rinzler run. Read it from the original log on the machine (`/var/tmp/jhan/l2-arm-<arm>/<tree>/log/1-2.log`) before the next run of the same arm writes over it.
- Use `-r` (read only threads in state R): threads that sleep in a system call are left alone. Without it `epoll_wait` returns EINTR at every sample.
- Do not follow forks (the default; `-f` follows them). The engines start the set-user-ID helper `fusermount3` for their statistics mount, and a traced process gets no privilege at exec.
- `p-positions.py --tsv --maps --binary-maps <path on the machine> --binary-local <path here> (--kernel START:SIZE | --kernel-sym REGEX)` finds the dot-product loop of the Muse Glimmer kernel in the listing of that exact file and reads the array addresses from the registers of the samples inside the loop: start of `s_pages` = rdx - 4 x token index register (r12 in builds of commit d78690dbf6, r14 in the nightly file of 2026-11-25), `dot_q` = rsp + constant (r13 in build E), key block = rax.
- Engine under the sampler: rinzler through the hook `WRAP` of `l2/l2-run.sh` and `l2/spwrap.sh` (my copies of the level L2 scripts with a settings file for delphi-3b35); runtron through the field "wrap" of a spec line of `i3b35-queue.sh`.
- Kernel addresses: own builds have symbols (pattern in `p-positions.py`); the nightly rinzler files are in the table `KERNELS` of `exec/amd-regress-20261127/tls-test-summary.py` (y: 0x88f68c0, size 0x337d; x: 0x887ced0, size 0x2787).

Rinzler by hand works on delphi-3b35 with these scripts (one engine on instance 1,2, port 13900, 16 huge pages, cell H = 4 users). The runs leave the huge page files `slice-4..7-of-8` of the account behind: remove the unmapped ones at the end.

Related: [[tron-attention-stack-position-effect]], [[delphi-3b35-ab-runtron-recipe]], [[andoria-b1a3-access-facts]] (IBS and perf limits there).
