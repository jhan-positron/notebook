# pr5022-amxoff-ab-20261126: does tron PR 5022 slow the code that runs when AMX is not used?

## Short version

The nightly test on the AMD machine andoria-b1a3 got 1.7 % slower for Muse Glimmer and 1.1 % slower for
llama-3.1-8b at 32 users with the first tron build that holds PR 5022. This test ran four tron builds on the Intel
test machine delphi-3b35 with AMX switched off. No build is slower there: Muse Glimmer changes by -0.25 % over all
6 commits (inside the band of ±0.31 %), and llama-3.1-8b gets 0.65 % to 0.75 % faster. The test does not reproduce
the drop, and the cause on the AMD machine is still open.

Result page: `exec/results/pr5022-amxoff-ab-20261126/report.html` (made by `gen_report.py`).

## Words used here

- tron: the inference program under test. runtron: its command-line tool. rinzler: the production server.
- AMX: Intel's tile-matrix instruction set. The AMD CPU does not have it. AVX: the older vector instruction set.
- AMX disabled: the run sets `TRON_AMX_DISABLE=1`. tron's CPU check then returns false, as on the AMD machine.
- Band: twice the larger standard deviation of the two compared builds.
- Chain: one script that runs the builds and the test runs one after the other, detached, on delphi-3b35.
- Cell: one model with one setting.
- TPS: tokens per second.

## The four builds

Time order on tron main. All use one recipe (`build-3b35.sh`), no source edit, target `runtron` only.

| Build | Commit | What it is |
|---|---|---|
| x | `73ab189135` | nightly build of 2026-11-25, the last one without PR 5022 |
| a | `1a7e0b637e` | last commit before PR 5022 (after PR 4466, PR 5174, PR 5405) |
| b | `67a380d9c0` | merge commit of PR 5022 |
| y | `d78690dbf6` | nightly build of 2026-11-26 and 2026-11-27 (after PR 5430, PR 5651) |

## Files

| File | Purpose |
|---|---|
| `build-3b35.sh` | builds one tree: `TAG=a\|b\|x\|y bash build-3b35.sh` (about 12 minutes on 22 of our CPUs) |
| `run-one.sh` | one runtron run: load snapshot first, refusal when our cards are open or our CPUs are busy |
| `chain.sh` | first chain: builds a and b, identity check, throughput of a, b and c (c = build b with AMX on) |
| `chain-range.sh` | second chain: builds x and y, throughput of x, a, b, y with AMX disabled |
| `collect.py` | reads the run logs, writes `summary.json`, prints the comparison table |
| `gen_report.py` | writes `report.html` from `summary.json` and from the machine-state file of the nightly watch |
| `models.amxoff.yaml` | model registry of the builds: Muse Glimmer 30B and llama-3.1-8b-instruct-good |
| `attn-objcmp.sh` | compares the compiled attention function of two builds: `bash attn-objcmp.sh a b` on delphi-3b35 (added 2026-11-28) |
| `paired-intervals.py` | prints the paired differences per pass and their 95 % intervals from `summary.json`, and the 97.5 % interval that a first of two looks would use (added 2026-11-28) |
| `attn-listing-equal.py` | compares the saved listings of the attention function of the builds x, a, b, y without their addresses, and prints the start address of the function modulo 64 (added 2026-11-28) |
| `two-look-coverage.py` | simulates how often a decision rule that looks at the data after 4 and after 8 passes gives a wrong verdict, for 95 % and for 97.5 % intervals (added 2026-11-28) |
| `binary-capability.sh` | counts the instructions of each CPU extension in one runtron build and lists its shared libraries: `bash binary-capability.sh y` on delphi-3b35 (added 2026-11-28) |

Results are in `exec/results/pr5022-amxoff-ab-20261126/`. Logs are in `exec/logs/pr5022-amxoff-ab-20261126-*.log`.

## How to run

All commands run on delphi-3b35. The chains use our half only (CPUs 96 to 143, FPGA cards of
`SYSTEM_CONFIG="--instance 1,2"`).

```
setsid nohup bash exec/pr5022-amxoff-ab-20261126/chain.sh >/dev/null 2>&1 </dev/null &
CELLS=l8b-tp4-cpu-hp64 STEPS=P setsid nohup bash exec/pr5022-amxoff-ab-20261126/chain.sh >/dev/null 2>&1 </dev/null &
setsid nohup bash exec/pr5022-amxoff-ab-20261126/chain-range.sh >/dev/null 2>&1 </dev/null &
nice -n10 taskset -c 96-143 python3 -B exec/pr5022-amxoff-ab-20261126/collect.py
```

- One chain at a time: both chains take the lock `/var/tmp/jhan/pr5022-amxoff-ab-20261126.chain.lock`.
- A chain is finished when its marker exists: `chain.done` or `range.done` in the results folder ("ok" = no failed run).
- Do not edit `chain.sh`, `chain-range.sh`, `run-one.sh` or `build-3b35.sh` while a chain runs. bash reads a script
  from the network file system in pieces.
- From the agent machine, a new results folder can stay invisible for minutes. Poll the marker over ssh, and run
  `collect.py` on delphi-3b35.

Cost on 2026-11-27: first chain 05:47 to 06:31 UTC, llama rerun 06:33 to 07:02 UTC, second chain 07:03 to 08:03 UTC.

## Results (2026-11-27)

Decode rate per user, mean of 4 runs, all with AMX disabled unless stated.

| Model and setting | x | a | b | y |
|---|---|---|---|---|
| Muse Glimmer, 8 users, prompt 1024, 1536 generated tokens, second chain | 51.89 TPS | 51.79 TPS | 51.82 TPS | 51.76 TPS |
| Muse Glimmer, same setting, first chain | | 51.86 TPS | 51.79 TPS | |
| llama-3.1-8b, 32 users, prompt 4096, 1536 generated tokens, CPU attention, 64 huge pages | 13.54 TPS (second chain) | 13.53 TPS (first chain) | 13.63 TPS (first chain) | 13.63 TPS (second chain) |

| Comparison | Difference | Band | Verdict |
|---|---|---|---|
| Muse Glimmer, y against x (all 6 commits) | -0.25 % | ±0.31 % | inside the band; all 4 paired differences are negative |
| Muse Glimmer, b against a (PR 5022), first chain | -0.14 % | ±0.53 % | inside the band |
| Muse Glimmer, b against a (PR 5022), second chain | +0.06 % | ±0.55 % | inside the band |
| llama-3.1-8b, b against a (PR 5022) | +0.75 % | ±0.17 % | outside the band, faster |
| llama-3.1-8b, y against x (all 6 commits) | +0.65 % | ±0.35 % | outside the band, faster |
| Control: Muse Glimmer, build b with AMX on against AMX disabled | +12.57 % | ±0.33 % | outside the band, faster |

- Prefill: every comparison with AMX disabled is inside its band.
- Path check: with `TRON_AMX_DISABLE=1` tron reported `amx_available: false`, and 0 K tokens were scored by AMX.
  With 1 user and temperature 0, builds a and b wrote identical tokens for both models (`identity.txt`).
- Load: our application cores were 0.0 % to 0.2 % busy before every counted run. Other users kept the other CPU
  socket 42.4 % to 42.5 % busy.

## Compiled attention function (added 2026-11-28)

`attn-objcmp.sh` lists the largest `self_attention` function of each model with objdump and compares the instructions
around the AVX scoring instruction `vdpbf16ps`. Results: `exec/results/pr5022-amxoff-ab-20261126/objcmp/`.

| Model | Build a (x) | Build b (y) |
|---|---|---|
| Muse Glimmer, function size | 10,119 bytes | 13,181 bytes |
| Muse Glimmer, stack frame | 9,408 bytes | 13,824 bytes |
| Muse Glimmer, `vdpbf16ps` instructions | 20 | 20 |
| llama-3.1-8b, function size | 12,920 bytes | 12,962 bytes |
| llama-3.1-8b, stack frame | 10,688 bytes | 10,752 bytes |
| llama-3.1-8b, `vdpbf16ps` instructions | 32 | 32 |

- Build x has the sizes of build a, and build y has the sizes of build b. So among the 6 commits only PR 5022 changes
  this function.
- Around the scoring instructions, 54 of 207 lines (Muse Glimmer) and 42 of 254 lines (llama-3.1-8b) differ. The
  differences are register names, stack offsets, padding and a few move instructions.
- Build b of Muse Glimmer adds work on the path without AMX: one call of `available()` per call of the function
  (address `12ccc13` in `objcmp/glm-b.dis`), a zero fill of 128 bytes after it, and one test of the stored result per
  visit (address `12cd2ec`). Build a of Muse Glimmer has no such call. llama-3.1-8b has the call in both builds.
  A reviewer found this on 2026-11-28. No time was measured for it.
- The generated code of Muse Glimmer (`gen/src/tron/h/tron/plugins/ingested_meta_models_Muse_Glimmer_30B.hpp`) is the
  same in the four build trees, except for 1,044 comment lines of the form `// [T:hash]`.

## Runs that do not count

The cell `l8b-tp4-cpu` (llama-3.1-8b, 32 users, prompt 4096, runtron's default of 16 huge pages) is not valid.
20 to 24 of the 32 requests failed in every run ("heap_v2: out of memory", "failed (capacity/OOM)"). Its 8 runs of
06:07 to 06:31 UTC stay in the results folder, and `collect.py` marks them "NOT COMPLETE, not compared". The cell
`l8b-tp4-cpu-hp64` repeats it with `--nr_hugepages 64`, and all 32 requests complete.

## Limits

- The test ran on an Intel CPU. It says nothing about the speed of the same machine code on the AMD CPU.
- The test used runtron. The nightly uses rinzler.
- The llama cell used the tp4 executor (one engine on four FPGA cards). The nightly series uses tp2.
- delphi-3b35 is not set up like the CI machines, and the runs wrote debug logs. The absolute rates are lower than
  in the nightly.
- 4 runs per build and model.

## Left on delphi-3b35

Four build trees of 12 GB each: `/var/tmp/jhan/b35-amxoff-a`, `-b`, `-x`, `-y`. They are git worktrees of
`/home/jhan/workspace/tron`. Remove one with `git -C /home/jhan/workspace/tron worktree remove --force <path>`.
Do not run `git worktree prune` there.
