# Check of PR 5022 on the AMD machine, 2026-11-26

**Short version:** jhan asked on 2026-11-26 to double check that PR 5022 has no effect on andoria-b1a3 (the AMD nightly machine), after the first nightly with the PR showed Muse Glimmer decode 1.6 % below its normal there. The CPU check of the PR returns false on andoria-b1a3, so the AMX kernels cannot run there. The PR still changes the compiled code of the non-AMX path for Muse Glimmer, and no speed test of that was possible on andoria-b1a3.

## The probe

- `amx_probe.cpp` holds lines 25-30 and 80-108 of `src/tron/kernels/amx_attn.cpp` at tron commit 67a380d9c0 (the merge of PR 5022), copied by `sed` without change, plus a `main` that prints the result.
- Build: `clang++-19 -O2 -std=c++20 -Wall -o amx_probe amx_probe.cpp` (Ubuntu clang 19.1.7 on both machines).

Output on andoria-b1a3 (AMD EPYC 9654), 2026-11-26 18:3x UTC:

    CPUID leaf 7.0 EDX: bit 22 (AMX-BF16) = 0, bit 24 (AMX-TILE) = 0, bit 25 (AMX-INT8) = 0
    tron::amx_attn_h128g4::available() = false

Output on delphi-3b35 (Intel Xeon 6962P), the control:

    CPUID leaf 7.0 EDX: bit 22 (AMX-BF16) = 1, bit 24 (AMX-TILE) = 1, bit 25 (AMX-INT8) = 1
    tron::amx_attn_h128g4::available() = true

With `TRON_AMX_DISABLE=1` on delphi-3b35 the same binary prints `available() = false`.

## State of andoria-b1a3 at 18:17 UTC

- No user logged in. No CI lease file (`/run/lock/systems-test-ci.lease`).
- `rinzler@0` and `rinzler@1` (the inference engines) run since 08:26 UTC. They hold all 8 FPGA cards and all 280 huge pages of 1 GB.
- The account jhan has no sudo there. The PCI resource files of the cards are readable by root only.
- `/var/cache/apt/archives/` holds the nightly packages of 2026-11-20 to 2026-11-26, the two of interest included (`tron_2026.11.25-73ab1891` and `tron_2026.11.26-d78690db`).
- Installed tools: clang 19.1.7, cmake, ninja, perf, gdb.

## Earlier night with the same pattern

On 2026-10-24 andoria-b1a3 ran the same tron build as on 2026-10-23 (`v2026.10.23-89e699f2`). Muse Glimmer decode fell from 79.26 to 77.97 TPS (-1.6 %), and llama-3.1-8b at 32 users fell from 29.26 to 27.89 TPS (-4.7 %). Both were back on 2026-10-26. Source: `data/nights.json`.

## Machine state per night (added 2026-11-27)

`machine-state.py` reads the Talos log of each nightly session of one machine (read-only, from the agent machine).
The long-run test writes about 800 monitor messages per night. The script takes the median per night of the CPU
frequency, CPU power, CPU temperatures, inlet temperature, fan speed and used memory, and writes
`machine-state-<machine>.json`.

    python3 -B machine-state.py andoria-b1a3 <cache folder for the raw logs> 2026-10-01 2026-11-27

Result for andoria-b1a3:

- Night of 2026-11-26 (the first night with the low rates): CPU power 262 W and 266 W, CPU temperatures 70 C and
  62 C, inlet air 25 C, fan 4900 RPM. The 6 nights before had 259 W to 267 W.
- 8 nights between 2026-11-05 and 2026-11-25 had inlet air of 25 C to 29 C. Muse Glimmer gave 79.10 TPS to
  79.84 TPS on them. So warm air alone does not explain 78.49 TPS.
- Night of 2026-11-27 (the second low night, read at 12:20 UTC after the night had ended): CPU power 262 W and
  265 W, CPU temperatures 70 C and 62 C, inlet air 24 C, fan 4900 RPM. Muse Glimmer gave 78.32 TPS.
- Night of 2026-10-24 (the earlier low night): inlet air 20 C.
- The log gives a CPU frequency of 2399 MHz to 2400 MHz in every sample of every night.
- Limits: the samples cover the long-run test, which starts after the performance test. The Talos log service
  returns the last 1000 log entries of a session only.
- A log read while a night runs holds no long-run samples. The script reads such a log again when the saved file
  is older than the end of the night.

The A/B test of the builds on delphi-3b35 with AMX disabled is in `intel-AMX/exec/pr5022-amxoff-ab-20261126/`.

## Groups of users per round (added 2026-11-27, changed 2026-11-28)

`engine-groups.py` reads the per-user samples of a night from Talos. It sorts the users of each round by rate and
cuts them into as many equal groups as the cell has engines (the users of one engine show the same rate). It gives
the rate of the fastest group, of the slowest group and their gap, and the percentiles of all 16-token samples.

    python3 -B engine-groups.py andoria-b1a3 <cache folder> 2026-10-21 2026-11-27 [cells]

- The groups are ranks per round. The samples carry no engine name, so the script cannot say which engine or which
  CPU socket a group is.
- `cells` is a list of `name=model:users:engines`. A round counts only when it has exactly that number of users.
  The default is the two nightly series on a machine with 8 cards.

Result for Muse Glimmer on andoria-b1a3 (`engine-groups-andoria-b1a3.json`, 35 nights):

- Baseline, 14 nights from 2026-11-12 to 2026-11-25: fastest group 80.27 TPS, slowest group 79.15 TPS, gap 1.12 TPS
  (smallest 0.61 TPS).
- Nights of 2026-11-26 and 2026-11-27: fastest group 78.65 TPS and 78.42 TPS, slowest group 78.38 TPS and 78.02 TPS,
  gap 0.27 TPS and 0.41 TPS.
- Night of 2026-10-24 (the earlier low night): fastest group 78.63 TPS, slowest group 77.23 TPS, gap 1.41 TPS.

- Since 2026-11-28 03:00 UTC the result also holds, per night and cell: the number of slow windows (`win_low_n`, a
  window more than 3 % below the median of its night), the slowest window (`win_min`), and the mean of all windows
  with and without the slow ones (`win_mean`, `win_mean_not_low`).

`check-doc-numbers.py` derives the numbers of sections 1.1 and 1.3 of `status/debug-amd-regression.md` again from
`data/nights.json` and from `engine-groups-andoria-b1a3.json`, and looks for each one in that document.

## Saved output of the read-only look (added 2026-11-28)

`login-20261126-readonly.txt` holds the output of the five ssh commands of 2026-11-26, 18:16 to 18:24 UTC: CPU,
processes, logins (`last`), package log, kernel and boot time, huge pages, memory. It was copied from the session
record without change.

The plan for the debugging is in `intel-AMX/muse-glimmer/status/debug-amd-regression.md`.
