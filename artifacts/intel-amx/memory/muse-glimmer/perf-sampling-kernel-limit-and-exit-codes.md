---
name: perf-sampling-kernel-limit-and-exit-codes
description: "perf sampling traps found on delphi-3b35 on 2026-12-04: the kernel lowers kernel.perf_event_max_sample_rate by itself (25,000 to 1,000 in 41 minutes) and then throttles even fixed-count events; the exit code of perf record (0 or 143) says which side ended first; how to plan a capture around both"
metadata:
  node_type: memory
  type: reference
  originSessionId: 17c15f54-4ac7-4095-9ae1-b6d1f796478f
  modified: 2026-12-05T03:08:18.717Z
---

Facts from the Intel perf capture of 2026-12-04 on delphi-3b35 (perf 6.8.12, kernel 6.8.0-138, Xeon 6962P).
Record: `exec/intel-amd-followup-20261203/intel-capture.md`, sections 15.3, 15.4, 15.9, 15.10, 15.13.

**The kernel lowers its own sample-rate limit**

- `kernel.perf_event_max_sample_rate` fell 25,000 -> 8,000 -> 3,000 -> 2,000 -> 1,000 between 21:33 and 22:14 UTC.
  No script set it. The kernel lowers it when the handling of samples takes more than
  `kernel.perf_cpu_time_max_percent` (25 there) of the time.
- At 1,000 all 16 pair runs had THROTTLE events (211 to 4,568 per run), also with fixed counts (`-c`). My rule
  excluded a throttled run, so the comparison inside one process gave NO RESULT.
- At 3,000 to 2,000 the same kind of pair run had no throttle event (part trial2).
- The value stays until root sets it or the machine starts again. Root: `sudo sysctl -w
  kernel.perf_event_max_sample_rate=25000`. Optional, and a risk on a shared machine: after that
  `kernel.perf_cpu_time_max_percent=0` stops the lowering (kernel warning "Dynamic interrupt throttling disabled,
  can hang your system!"). While that value is 0 or 100 the kernel refuses a write of the limit (EINVAL), so set
  the limit first. Source: kernel documentation `admin-guide/sysctl/kernel` and `kernel/events/core.c`
  (`perf_proc_update_handler`), read through a web search, not tried on the machine.
- Kernel rule for the throttle (source, not checked by a run): sample interrupts per timer tick of a CPU =
  limit / HZ, rounded up (`max_samples_per_tick`). delphi-3b35 has `CONFIG_HZ=1000` (read 2026-12-05 03:04 UTC from
  `/boot/config-6.8.0-138-generic`, record section 15.13). So the limit 1,000 allows 1 sample interrupt per tick of
  1 ms, and 25,000 allows 25. Two pair runs at 25,000 would test the rule on the machine (not done).

**How to apply**

- Read both sysctl values in the preflight AND before every sampling run. Put a floor into the start check, and
  stop when the limit is under it.
- Run the runs that need clean samples first. A trial with `-F 8000` gave 23,170 throttle events in one run, and
  the fall of the limit started in that part.
- Use fixed counts (`-c`) for PEBS load samples, not `-F`.
- Name the limit in the design section on kernel values ("a value that perf sampling can change").
- The fall is a side effect on a shared machine: report it to jhan. The restore needs root and his word.

**Exit code of perf record**

- 0: its `sleep` window ended before the sampled threads ended. 143 (128 + SIGTERM): the sampled threads ended
  first, and the data file is complete. `perf stat` with the same structure always ends with 0.
- perf record needs about 0.3 s before it samples (est. from sample counts). A window that must end before the
  threads has to be that much shorter.
- A rule on the exit code must say which case it expects: 143 for a run that the capture holds to its end, 0 for a
  window inside the run.

**Other traps**

- Events that are not precise events (form lc: one interrupt per sample) changed the timing of the program: own
  difference +3.6 to +5.3 % against +1.7 to +2.0 % in the other forms. Do not use them for a comparison inside one
  process.
- One PEBS sample of 218,227 had the data address 0x10. My rule had no tolerance, so the formal line of the tron
  capture is NO VERDICT. Write a tolerance for bad sample fields into the rule before the run.
- A look outside the rule after the runs (`hello/kvmini4_pair_report.py --post-hoc`) carries that label in every
  output and replaces no result of the rule.

Related: [[andoria-07-perf-ibs-recipe]], [[intel-amd-difference-plan]], [[test-readout-before-queue-ends]],
[[timed-runs-keep-side-commands-off]].
