---
name: delphi-3b35-cpu-set-and-stream-load
description: "delphi-3b35 facts measured 2026-12-04 - second hardware threads of our cores, threads of the other account without a pin that sleep on our CPUs, the read-only start check, memory read load numbers of our socket"
metadata:
  node_type: memory
  type: reference
  originSessionId: 62013e3d-656a-4524-adf5-03b755751b4e
  modified: 2026-12-04T03:35:14.694Z
---

Facts measured on delphi-3b35 (the Intel test machine) on 2026-12-04, 03:26 to 03:30 UTC, in the matched-load
test of the Intel against AMD work.

- Second hardware threads of our cores 96-143: the CPUs 240-287 (core number + 144). All are on socket 1 and on
  memory node 1.
- The three rinzler processes of the account disagg (the other user) pin their busy threads to CPUs of socket 0.
  Each process also has 24 threads without a pin (list 0-287). Many of them sleep on CPUs of our set. They used
  0.000 CPUs in three 5 s samples (0.0001 to 0.0002 CPUs as a mean since the process start).
- The "process_affinity" that `exec/3b35-inspect-20261112/load-snapshot.sh` prints is the list of the main thread
  only (`taskset -cp` of the process number). Do not read it as the affinity of all threads.
- The service platformd (112 threads) has no pin either. It used 0.02 to 0.03 CPUs on our set.
- Read-only start check: `exec/intel-amd-followup-20261203/icap/our-cpus-check.py`. Run it on the machine as
  `taskset -c 72-74 python3 -B <file> [seconds]`, or through the wrapper `icap/h3b35.sh chk`. It prints the
  sibling CPUs, the busy share of our 96 CPUs, CPU use and affinity of other accounts, free memory of node 1,
  `kernel.perf_event_paranoid`, and one verdict line (START OK or DO NOT START with the reason).
- Memory read load with membw (`exec/amd-regress-20261127/membw.c`, binary `hello/membw.v3`, 48 MiB for each
  thread): one thread on a core reads about 12.4 GB/s, the same from 24 to 36 cores (447 GB/s with 36). 48 cores
  read 515.8 GB/s (10.75 GB/s each). The second hardware threads add only 3.5 to 5 %.
- Under this load the lab program kvmini4 got slower by 1.07 to 1.16 times (16 query rows) and by 1.40 times at
  most (4 query rows). The rule of the main session for a "matched load" (1.5 times) was not reached.
- Transparent huge pages are set to madvise there.

Record: README.md rows of 2026-12-04 03:34 and the section "Matched-load test on delphi-3b35" of intel-queue.md,
both in `exec/intel-amd-followup-20261203`. Step table tool: `icap/m5_table.py`.

Related: [[delphi-3b35-worker-cpu-frequency]], [[timed-runs-keep-side-commands-off]],
[[kvhello-kvmini-amd-offset-repro]].
