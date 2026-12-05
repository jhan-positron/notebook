---
name: timed-runs-keep-side-commands-off
description: "On a shared test machine with a run of mine active: no side command on the engine's CPUs, no taskset or extra environment on the start command of a queue or of its waiter (the runs inherit them), and read the clock before writing a time; three slips of 2026-12-01 on delphi-3b35"
metadata:
  node_type: memory
  type: feedback
  originSessionId: bcce4ec2-7119-4cba-beb7-37dbeb925f9a
  modified: 2026-12-01T22:08:24.221Z
---

My own lesson, not a rule that jhan stated. On 2026-12-01 on delphi-3b35 (work `intel-AMX/exec/pr5666-intel-amd-20261201`) I made three slips while timed runs of mine were active. Each is in the state table of that folder's README.

- I started a small test program with `taskset -c 96` during a timed run. CPU 96 is one of the 56 CPUs of our engine (96 to 143 and 223 to 230 with `SYSTEM_CONFIG="--instance 1,2"`). The run looked like its neighbours, and I ran one more pair to cover it.
- I started the waiter of the next queue under `taskset -c 0-23`, to keep the waiter off our CPUs. The queue, the run script and runtron would have inherited that mask, which is the CPU socket of the other users. I ended the waiter 14 s later, before it had started a run.
- I started a later chain with `env CPU=96` (a setting for the file copies of the rinzler queue scripts). The runtron queues behind it inherited the variable. The tron source reads no variable of that name, so no result changed.

Also: my typed times ran up to 9 minutes ahead of the clock again (see [[amd-fix-execution]] for the same slip on 2026-11-29).

**Why:** a side command on an engine CPU can change one run of a pair, and an inherited CPU mask can move our threads onto the half of another user. Both are hard to see afterwards.

**How to apply:**
- While a run is active on a shared test machine, send only read-only commands that need no CPU pin, or wait for the pause between two runs. Never pin a side command to an engine CPU.
- The start command of a queue, a chain or a waiter carries nothing that the runs must not inherit: no `taskset`, no `nice`, no extra environment. Put such settings inside the script that needs them. The rinzler scripts (`l2-start.sh`) start the engine with `env -i`; the runtron scripts (`rt-one.sh`, `i3b35-one.sh`) inherit the whole environment.
- After every start command, list the new processes with their CPU mask (`taskset -pc <pid>`) before the first run begins.
- Write a time into a record only from `date -u`, or let a helper stamp it (`add-row.py` of that folder). This holds
  for every time that I type: a status line to jhan, a time inside the text of a record row, and a time range
  (slips of 2026-12-04: a status line, and a row text "between 22:50 and 23:45 UTC" that the file times corrected).

Related: [[delphi-3b35-ab-runtron-recipe]], [[amd-regress-execution]].
