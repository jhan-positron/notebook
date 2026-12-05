---
name: delphi-3b35-worker-cpu-frequency
description: "On delphi-3b35 with all 48 worker CPUs busy, 44 run at the base frequency 2.70 GHz and the CPUs 108, 109, 126, 127 at about 4.0 GHz (measured 2026-12-04); matters for absolute Intel times and for per-thread read-outs"
metadata:
  node_type: memory
  type: project
  originSessionId: 62013e3d-656a-4524-adf5-03b755751b4e
  modified: 2026-12-04T02:51:32.022Z
---

Measured 2026-12-04 02:44 UTC on delphi-3b35 (Intel Xeon 6962P), our worker CPUs 96-143, with kvhello level 4 on
all 48 CPUs as the load (sysfs `scaling_cur_freq`, three samples 4 s apart):

- 44 CPUs read 2.699945 to 2.700027 GHz (the base frequency, no turbo).
- The CPUs 108, 109, 126 and 127 read 4.34 to 4.40 GHz in the first sample and 3.99 to 4.32 GHz in the later two.
- In 31 of 31 kvhello scans that hold them, these four CPUs ran a visit in 0.70 to 0.76 times the time of the
  median thread. Scans on the CPUs 96-107 have no fast thread.
- The sysfs settings are equal for all 48 CPUs: intel_pstate active, governor performance, 0.8 to 4.4 GHz, base
  2.7 GHz, `no_turbo` 0.
- The cause is not known. My hypothesis, not tested: a speed-select setting gives turbo to a few cores. Reading
  it needs root (`intel-speed-select --info`).

**Why:** the Intel CPU needed about 1.9 times the visit time of the AMD CPU (EPYC 9654) in the kvhello mirror,
and this frequency fact is part of that. A read-out over all threads mixes two speed classes.

**How to apply:**

- Pairs of runs on the same CPUs stay valid. Say in a report that absolute Intel times are times at 2.7 GHz for
  44 of 48 worker CPUs.
- For a per-thread read-out, split the four fast CPUs from the rest. Tool:
  `exec/intel-amd-followup-20261203/icap/h4_by_cpu.py`.
- Measure again before relying on it (firmware or settings can change): `icap/freq-look.sh` in the same folder,
  started through `icap/h3b35.sh`. It is not a timed run.
- Record: `exec/intel-amd-followup-20261203/intel-queue.md`, result 4 of the section on the kvhello and kvmini
  runs. Raw file: `exec/results/intel-amd-followup-20261203/delphi-3b35/hello/freq-look.txt`.

Related: [[delphi-3b35-ab-runtron-recipe]], [[timed-runs-keep-side-commands-off]], [[kvhello-kvmini-amd-offset-repro]].
