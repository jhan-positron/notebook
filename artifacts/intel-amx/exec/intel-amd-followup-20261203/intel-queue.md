# intel-queue.md: the queue "fq" on delphi-3b35 (items 1 and 3 of the follow-up)

Record of the fork session that owns delphi-3b35 (the Intel test machine) for this work. The record of the whole
follow-up is `README.md` in this folder. Started 2026-12-03 23:20 UTC.

## Short version

One detached queue of 115 runs on the Intel CPU measures two things. Part 1 compares tron main with and without
the prefetch request for the K rows (the draft fix), with AMX on and with AMX off. Part 2 runs the probe build
with AMX on at the slow and the fast array offset, without and with the request.

## jhan's prompt items that this queue serves, word for word

> - If not yet, please measure this prefetch fix on Intel. We need to make sure it does not introduce regression at Intel

> ```
> Not tested. AMX (an instruction set of the Intel CPU) is off in every Intel run, so that both CPUs run the same loop code. The production runs have AMX on.
> ```
> - this is a worthy test

## Words used here

- **tron**: the inference program under test. **rinzler**: its production server. **Build**: a compiled tron program.
- **AMX**: an instruction set of the Intel CPU for matrix products. **AMX on**: the default, as in production.
  **AMX off**: the variable `TRON_AMX_DISABLE=1`. The Intel CPU then runs the dot-product loop that the AMD CPU runs.
- **K row**: the stored key vector of one token (256 bytes). **Prefetch request**: an instruction that asks the CPU
  to load data ahead. The draft fix asks for the K row that the loop reads 8 key tokens later.
- **Base build (arm B)**: build b, tron main `da12ea94c2`, staged as `swdbuild.b-da12ea94`, rinzler sha256
  `28488d229c210fda`. **Fix build (arm F)**: build A, the same commit plus the request (local commit `d75c66968e`),
  staged as `swdbuild.a-d75c6696`, sha256 `9491789a023603a1`.
- **Probe build Y (arm Y)**: a test build with block timers and switches (`TRON_PROBE_*`), commit `8ea3868a3f`.
- **Nightly build y (arm y)**: the nightly package of 2026-11-26, all models.
- **Arm**: one build under test in the run scripts. **Cell**: one model with one load. Cell T = Muse Glimmer 30B on
  one engine (4 FPGA cards) with 4 users, prompt 2048, 1,024 generated tokens. Cell X = the same with 16 users.
  Cell H = the same engine with 4 users, prompt 1024, 1,536 generated tokens.
- **Pilot run**: a run with tron's own attention timers (`TRON_ATTN_STATS=1`).
- **Layer time**: the mean time of one software-attention layer (a model layer whose attention the CPU computes),
  in us (microseconds), from tron's timers. **Decode rate**: generated tokens per second per user, as the load
  client reports it (`summary.tps`, the mean over the generated tokens 896 to 1,024).
- **AMX share**: the share of the key tokens of the CPU that the AMX code worked on, in percent.
- **Settings of part 2**: A0 and B0 = the array that the softmax step writes at offset 512 (slow on the AMD CPU)
  and at offset 2,304 (fast on the AMD CPU). A8 and B8 = the same with `TRON_PROBE_K_PREFETCH=8`.
- **Offset**: the start address of an array modulo 4,096 bytes.
- **Pair**: two runs, one directly after the other. **Interval**: the 97.5 % confidence interval of the mean of the
  pair differences: mean ± f x sd, f = 1.0045 for 8 pairs and 1.2914 for 6 pairs.

## Desk check of the two builds of part 1 (done 2026-12-03 23:23 UTC, before any run)

Tools: `kernel-pair.py`, `prefetch-count.py`, `frame-read.py`, `text-compare.py` of the earlier work. Outputs:
`exec/results/intel-amd-followup-20261203/build/*-base-fix.txt`.

| Quantity | Base build | Fix build |
|---|---|---|
| sha256 of rinzler (16 digits) | `28488d229c210fda` | `9491789a023603a1` |
| Thread-local block (TLS) | 16,497 bytes | 16,497 bytes |
| Muse Glimmer kernel: size, instructions | 13,181 bytes, 2,316 | 13,195 bytes, 2,310 |
| Muse Glimmer kernel: stack frame | 13,824 bytes | 13,824 bytes |
| Score array `s_pages` in the frame | stack pointer + 1,472 | stack pointer + 1,472 |
| Query copies `dot_q` in the frame | stack pointer + 9,664 | stack pointer + 9,664 |
| Predicted offsets at the default glibc setting | `s_pages` 3,968, `dot_q` 3,968 | `s_pages` 3,968, `dot_q` 3,968 |
| Prefetch instructions in the Muse Glimmer kernel | 0 | 4 (`prefetcht0`, 2,048 to 2,240 bytes ahead) |
| Dot-product block | 23 instructions | 23 instructions, equal |
| Loop per key token | 207 instructions | 213 instructions |
| llama-3.1-8b kernel: stack frame | 10,752 bytes | 10,688 bytes |

- The two builds place the Muse Glimmer arrays at equal offsets by the desk rule. The frames and the TLS blocks
  are equal. So a difference of part 1 is not a placement difference. Two position runs of the smoke list measure
  the offsets (see the State table).
- Outside the dot-product block the compiler made other changes: 94 lines of the kernel differ at the loosest
  level of the comparison (other registers and other stack slots). So part 1 measures the whole fix build, not the
  4 prefetch instructions alone. Part 2 measures the request alone, with one build and a switch.
- The llama-3.1-8b kernel has frames of different size (64 bytes). This queue runs Muse Glimmer only. A llama
  comparison of these two builds would have to measure the array offsets first.

## Design (fixed 2026-12-03 23:26 UTC, before the first run)

Run list: `i3b35/specs/fq.spec`, written by `make-fq-spec.py queue`. 115 runs, one engine each on `--instance 1,2`
(our half of the machine), 16 huge pages of 1 GiB, 1 round per run, all runs are pilot runs.

| Part | Arms | Cells | Settings | Count | Passes |
|---|---|---|---|---|---|
| 1 | F against B | T, X | AMX on, AMX off | 8 pairs per cell and AMX mode: 64 runs | T on 81001-81008, T off 82001-82008, X on 83001-83008, X off 84001-84008 (both arms carry the same pass) |
| 2 | Y, AMX on | T, X | A0, B0, A8, B8 | 6 rounds per cell: 48 runs | T: A0 85001-06, B0 86001-06, A8 87001-06, B8 88001-06. X: A0 91001-06, B0 92001-06, A8 93001-06, B8 94001-06 |
| refs | y, AMX on | H | default | 3 runs | 80901 (start), 80902 (after round 4), 80903 (end) |

- **Order.** One round holds the blocks: T pair AMX on, T probe settings, X pair AMX on, X probe settings, T pair
  AMX off, X pair AMX off. The block order turns by one place from round to round. The rounds 7 and 8 hold part 1
  alone. So a drift of the machine hits both parts and all cells alike.
- **Order inside a pair.** The fix build runs first in the rounds 1, 2, 5, 6, and the base build in the others.
- **Order of the probe settings.** Round 1: A0 B0 A8 B8. Round 2: B8 A8 B0 A0. Round 3: B0 A0 B8 A8. Round 4:
  A8 B8 A0 B0. Rounds 5 and 6 repeat the rounds 1 and 2. This is the order of the AMD list of the earlier test.
- **Time, est.** from the stored run times (cell T 57 s, cell X 110.5 s, cell H 56 s, gap 3.7 s; they come from
  runs with AMX off): 56 runs of cell T, 56 runs of cell X, 3 runs of cell H, about 2 h 50 min.

### Rule of part 1 (fixed by the main session before the run)

Per cell and AMX mode, 8 pairs. The difference of pair i is fix minus base in percent of the base run.

- **Layer time.** "no loss of the yardstick size": the upper end of the interval is below +1.17 %. "loss": the whole
  interval is above +1.17 %. "open": every other case. The yardstick 1.17 % is 2.6 us over 221.82 us, the limit of
  the earlier Intel tests.
- **Decode rate.** "no loss of the yardstick size": the lower end of the interval is above -0.85 %. "loss": the whole
  interval is below -0.85 %. "open": every other case. 0.85 % is half of the 1.7 % yardstick of the nightly test
  for Muse Glimmer.
- The read-out also says whether the interval excludes 0.
- **Noisy queue.** When the three reference runs span more than 1.17 % of their mean layer time, no verdict of the
  queue is valid. This is the rule of the earlier Intel queues.

**Prediction for part 1:** no loss in any of the 4 cases. With AMX on the changed loop works on about 5 % of the
key tokens of the CPU (4.82 % in the stored reference runs of nightly build y). With AMX off the request of the
probe build gave a lower layer time on this CPU in the earlier test 10 (-0.53 % with 4 users, -0.99 % with 16 users).

### Rule of part 2

Per cell, 6 rounds. Three differences, each paired inside a round, in percent of the second term:
A0 - B0 (the offset without the request), A8 - A0 (the request at offset 512), B8 - B0 (the request at offset 2,304).

- **Layer time.** "same": the whole interval is inside ±1.17 %. "differs": the whole interval is outside. "open":
  every other case.
- **Decode rate.** The same words with ±0.85 %.
- **Block timers** (exploring, no limit): the mean block time of the dot-product loop and the share of slow blocks,
  for the same three differences. With AMX on the loop works on the pages that the AMX code leaves (the newest,
  incomplete page and pages that are partly visible). So these timers describe that share alone, and they say
  nothing about the K row reads of the AMX code.

**Prediction for part 2:** all six layer-time verdicts and all six decode-rate verdicts are "same".

### What the queue does not measure

- Counted passes (runs without timers) as the nightly test reads them. Every run here has the timers on, so the
  decode rate is a rate of pilot runs.
- llama-3.1-8b, and the cell G of the nightly test (2 engines).
- The corrected address arithmetic of the draft (handoff `muse-glimmer/status/12-1-handoff.md`, section 4, point
  10). The corrected code will be a new build.
- The arrays of the AMX code path. The probe switches move the arrays of the dot-product loop alone.

## Smoke list

`i3b35/specs/smoke-fq.spec` (`make-fq-spec.py smoke`), queue name `fqsmoke`, 6 runs in cell T:

| Run | What | Check (`smoke-check-fq.py`) |
|---|---|---|
| `T__B__p80991` | base build, AMX on | complete, 1 engine on instance 1,2, 4 users, 16 huge pages, sha256, 55 workers, timers of 39 layers, AMX share above 50 % |
| `T__F__p80991` | fix build, AMX on | the same |
| `T__F__p80992` | fix build, AMX off | the same, AMX share 0 % |
| `T__Y__p80993` | probe build Y, AMX on, setting B8 | the same as AMX on, the environment holds the switches, block timers present |
| `T__B__p80994`, `T__F__p80994` | position runs, AMX off: the stack pointer sampler (`spwrap.sh`, `spsample`) starts rinzler | read with `p-positions.py`: offsets of `s_pages` and `dot_q` of both builds |

### Results of the smoke queue (ran 2026-12-03 23:26:11 to 23:32:04 UTC, end marker "done", 0 repeated attempts)

All six runs passed `smoke-check-fq.py` ("SMOKE-CHECK: all passed"). Output: `smoke-fq-check.txt` in the results
folder of the machine. The numbers below are single runs. They show that every run form works. They compare nothing.

| Run | What | Layer time, us | Decode rate, tokens/s per user | AMX share, % |
|---|---|---|---|---|
| `T__B__p80991` | base build, AMX on | 224.43 | 79.923 | 96.28 |
| `T__F__p80991` | fix build, AMX on | 225.00 | 79.541 | 96.28 |
| `T__F__p80992` | fix build, AMX off | 251.19 | 73.438 | 0.00 |
| `T__Y__p80993` | probe build Y, AMX on, setting B8 | 226.30 | 79.315 | 96.28 |
| `T__B__p80994` | base build, AMX off, position run | 253.30 | 72.851 | 0.00 |
| `T__F__p80994` | fix build, AMX off, position run | 252.04 | 73.252 | 0.00 |

- `TRON_ATTN_STATS=1` works on the builds of tron main `da12ea94c2`. No earlier run had tested this.
- With AMX on, the AMX code worked on 96.28 % of the key tokens of the CPU. So the dot-product loop (the code that
  the fix changes) worked on 3.72 %.
- Probe build Y with AMX on: the block timers counted 480,948 blocks, with a mean block time of 3,908.3 ticks. The
  engine log holds the line "attn_probe: K prefetch 8 rows ahead".

**Measured array offsets of the two builds of part 1** (position runs, AMX off, 108 samples each):

| Quantity | Base build (`T__B__p80994`) | Fix build (`T__F__p80994`) |
|---|---|---|
| Lines inside the kernel | 793 lines of 51 threads | 655 lines of 51 threads |
| Lines inside the dot-product loop | 419 | 321 |
| Stack pointer modulo 4,096 | 2,496 (all lines) | 2,496 (all lines) |
| Offset of `s_pages` | 3,968 (all loop lines) | 3,968 (all loop lines) |
| Offset of `dot_q` | 3,968 (all loop lines) | 3,968 (all loop lines) |
| Offset of the key block | 0 | 0 |

- The measured offsets are equal in both builds, and they equal the desk prediction (3,968 and 3,968).
- The tool `p-positions.py` did not find the dot-product loop of the fix build. The fix build computes the address
  of the K row before the loop, so the loop has another instruction form. `fq-positions.py` runs the same tool
  with the loop given by hand (0x1404a20 to 0x1404ab4, token index in register r15). With the loop values of the
  base build it gives the same output as the tool itself.

## How to read the queue

All commands run on the agent machine. They read the shared results folder alone.

- Progress: `bash exec/intel-amd-followup-20261203/watch-fq.sh fq 112 81001 94006 [<seconds>]` (it counts the 112
  runs of the parts 1 and 2). Or list `exec/results/intel-amd-followup-20261203/delphi-3b35/l2/*.ok`.
- End marker: `exec/results/intel-amd-followup-20261203/delphi-3b35/queue-fq.done` (text "done"). The file
  `chain-extra-fq.done` beside it holds the result word of the last chain.
- Whole read-out: `python3 -B exec/intel-amd-followup-20261203/fq-readout.py --json <results folder>/fq-readout.json`.
  Before the queue has ended it prints "INTERIM" and no verdict word.
- One line per run: `python3 -B exec/intel-amd-followup-20261203/fq-readout.py --runs T__F__p81001 T__B__p81001`.

## Results of the queue fq (read 2026-12-04 02:13:56 UTC)

Files: `fq-readout.txt` and `fq-readout.json` in `exec/results/intel-amd-followup-20261203/delphi-3b35/`.

**What ran.** 115 of 115 runs, each at its first attempt, from 2026-12-03 23:36:44 to 2026-12-04 02:13:26 UTC.
No run failed, no run was repeated, and no run was left out. Every run had the planned environment and the
planned sha256 of rinzler.

**Is the queue valid?** The three reference runs (nightly build y, 4 users, AMX on, passes 80901 to 80903) have a
layer time of 225.04, 226.36 and 225.23 us. Their span is 0.59 % of the mean. The limit is 1.17 %. So the queue
is not noisy, and the verdicts are valid.

**Load of the machine.** Before the queue (10 s sample, 23:36:27 UTC): socket 0 was 42.5 % busy by three rinzler
processes of the account disagg (61.58 CPUs). Socket 1 was 0.1 % busy, and our CPUs 0.0 %. The sample before
each run gave 21.22 to 21.47 % for all CPUs, 42.41 to 42.60 % for memory node 0 and 0.00 to 0.35 % for memory
node 1, which holds our CPUs.

### Item 1: "please measure this prefetch fix on Intel. We need to make sure it does not introduce regression at Intel"

Fix build minus base build in percent of the base run. 8 pairs per case. The interval is the 97.5 % interval of
the mean of the pair differences. Rule: section "Rule of part 1".

| Case | Passes | Layer time, us (fix, base) | Difference, interval | Verdict | Decode rate, tokens/s per user (fix, base) | Difference, interval | Verdict |
|---|---|---|---|---|---|---|---|
| 4 users, AMX on | 81001-81008 | 226.13, 226.38 | -0.114 % (-0.757 to +0.530) | no loss of the yardstick size | 79.370, 79.376 | -0.005 % (-0.784 to +0.774) | no loss of the yardstick size |
| 4 users, AMX off | 82001-82008 | 252.26, 253.22 | -0.379 % (-0.748 to -0.010) | no loss of the yardstick size | 73.174, 72.980 | +0.267 % (-0.168 to +0.703) | no loss of the yardstick size |
| 16 users, AMX on | 83001-83008 | 518.86, 518.88 | -0.002 % (-0.375 to +0.370) | no loss of the yardstick size | 34.883, 35.065 | -0.513 % (-1.270 to +0.243) | **open** |
| 16 users, AMX off | 84001-84008 | 656.92, 667.06 | -1.519 % (-1.727 to -1.311) | no loss of the yardstick size | 29.446, 29.142 | +1.044 % (+0.654 to +1.435) | no loss of the yardstick size |

- The layer time shows no loss in any of the 4 cases. With AMX off the fix build is faster: the interval excludes
  0 with 4 users and with 16 users.
- The decode rate shows no loss in 3 of the 4 cases. The case "16 users, AMX on" is open: the interval includes 0,
  and its lower end (-1.270 %) is below the limit of -0.85 %. So the 8 pairs do not exclude a loss of the
  yardstick size in the decode rate of this case.
- Observation on the open case. 3 of the 8 base runs (rounds 1, 5 and 6) have 35.27 to 35.43 tokens/s. The other
  5 base runs and all 8 fix runs have 34.78 to 34.96 tokens/s. The layer time of these 3 base runs is 517.55 to
  518.11 us, against 518.39 to 520.53 us in the other 5 base runs. That is 0.05 to 0.6 % lower, while their decode
  rate is 0.9 to 1.9 % higher. So the layer time of the CPU attention does not explain the two levels of the
  decode rate. `Insufficient data` to name their source. A repeat of this case with more pairs would show whether
  the fix build reaches the higher level too.
- Prediction "no loss in any of the 4 cases": holds for the layer time (4 of 4). For the decode rate it holds in 3
  cases, and 1 case is open.
- Measures without a limit (exploring). With AMX off the join wait per job is lower in the fix build: -5.633 %
  (-9.287 to -1.979) with 4 users and -6.181 % (-7.671 to -4.692) with 16 users. The own time of the workers per
  key token is lower too: -2.153 % (-3.367 to -0.939) and -3.343 % (-3.744 to -2.942). With AMX on all four
  intervals include 0.
- The test compares the whole fix build with the whole base build (see the desk check above). It had 8 pairs per
  case on one Intel machine.

### Item 3: "Not tested. AMX ... is off in every Intel run ... The production runs have AMX on." - "this is a worthy test"

Probe build Y with AMX on. 6 rounds per cell, paired inside a round, in percent of the second term. A0 and B0 =
the array that the softmax step writes at offset 512 and at offset 2,304. A8 and B8 = the same with the prefetch
request 8 key tokens ahead. Rule: section "Rule of part 2". The AMX code worked on 96.28 % (4 users) and 96.31 %
(16 users) of the key tokens of the CPU.

| Cell | Contrast | Passes | Layer time, us | Difference, interval | Verdict | Decode rate, tokens/s per user | Difference, interval | Verdict |
|---|---|---|---|---|---|---|---|---|
| 4 users | A0 - B0 (the offset) | 85001-06, 86001-06 | 226.87, 226.15 | +0.321 % (-0.137 to +0.780) | same | 79.213, 79.467 | -0.318 % (-1.018 to +0.382) | open |
| 4 users | A8 - A0 (request at 512) | 87001-06, 85001-06 | 226.94, 226.87 | +0.032 % (-0.419 to +0.483) | same | 78.968, 79.213 | -0.308 % (-0.564 to -0.053) | same |
| 4 users | B8 - B0 (request at 2,304) | 88001-06, 86001-06 | 226.88, 226.15 | +0.324 % (-0.056 to +0.703) | same | 79.199, 79.467 | -0.336 % (-1.154 to +0.483) | open |
| 16 users | A0 - B0 (the offset) | 91001-06, 92001-06 | 522.95, 522.49 | +0.087 % (-0.196 to +0.371) | same | 34.664, 34.771 | -0.307 % (-0.941 to +0.327) | open |
| 16 users | A8 - A0 (request at 512) | 93001-06, 91001-06 | 522.51, 522.95 | -0.084 % (-0.243 to +0.076) | same | 34.739, 34.664 | +0.219 % (-0.333 to +0.770) | same |
| 16 users | B8 - B0 (request at 2,304) | 94001-06, 92001-06 | 522.13, 522.49 | -0.069 % (-0.393 to +0.256) | same | 34.763, 34.771 | -0.021 % (-0.867 to +0.824) | open |

- With AMX on, the layer time does not depend on the offset, and the prefetch request does not change it: "same"
  in 6 of 6 contrasts.
- The decode rate is "same" in 2 contrasts and "open" in 4. Every open interval includes 0. An open interval is
  wider than the limit of 0.85 % on one side. It is no sign of a difference.
- Prediction "all six layer-time verdicts and all six decode-rate verdicts are same": holds for the layer time. It
  fails by its text for the decode rate (2 same, 4 open).
- Block timers of the dot-product loop (exploring, no limit). With AMX on this loop works on the pages that the
  AMX code leaves, about 3.7 % of the key tokens. The mean block time is lower with the request: -0.593 % (-1.115
  to -0.072) for A8 - A0 with 4 users, -1.559 % (-2.505 to -0.614) for A8 - A0 with 16 users and -2.001 % (-2.612
  to -1.390) for B8 - B0 with 16 users. For B8 - B0 with 4 users the interval includes 0 (-0.861 %, -2.014 to
  +0.293). The offset contrast A0 - B0 includes 0 in both cells (+0.167 % and -0.214 %).
- The test had 6 rounds per cell on one Intel machine. Its result is an observation. It is not a proof.

## Results of the kvhello and kvmini runs after the queue (2026-12-04 02:16 to 02:46 UTC)

These runs serve the hello-world item of jhan's prompt on the Intel CPU. The main session ordered them in its
messages of about 01:50, 02:14 and 02:33 UTC. All files are in
`exec/results/intel-amd-followup-20261203/delphi-3b35/` (below: RD). All times are UTC.

### "A hello-world experiment: ... the goal is to repro the delay using a relative simple C code on AMD."

**Short version.** The test programs that show the offset effect on the AMD CPU show no effect on the Intel CPU.
That holds for the same binary with the same options (35 scans, no slow setting), and it holds when the Intel CPU
reads the K rows at the rate of the AMD CPU (39 runs, all differences between -0.34 and +0.13 %). The runs do not
name the feature of the two CPUs that makes the difference, and the counter capture on the Intel CPU did not run.

**Words used in this section.**

- **kvhello**: the small C program of `hello/` that imitates the attention kernel of tron. **Level 3**: the form
  with a simple softmax step. **Level 4**: tron's exact step after the row loop. **Level 5**: level 4 plus tron's
  code per row. **Level 6 (job mode)**: level 5 as jobs of 3 or 4 visits with an idle gap before each job.
- **kvmini**: the short form of level 3. **kvmini4**: the short form of level 4. **kvmini4.hN**: kvmini4 built with
  N query rows in place of 16 (lab copy `hello/kvmini4_heads.c`). Fewer query rows give a shorter row loop per
  block, so the program reads the K rows at a higher rate.
- **Visit**: the work on one block of 64 K rows. **Row loop**: the dot products of the K rows with the query rows.
  **Softmax part**: the softmax step and the sums over the V rows.
- **S, Q, W**: three arrays of 4,096 bytes in thread-local storage. S holds the scores, Q the query rows, and W is
  the array that the softmax step writes. **Offset**: the start address of an array modulo 4,096 bytes.
- **Scan**: one run of kvhello over 64 offsets, 30 repetitions each. **Scan w**: W alone moves, S and Q stay at
  2,304. **Scan all**: S, Q and W move together.
- **Slow setting** (rule of `hello/kvhello_scan.py`, fixed in `README.md`): the reference is the median setting. A
  setting is slow when the whole 97.5 % interval of its paired difference lies above +1.0 % of the median visit
  time.
- **AMD numbers**: andoria-07 (2 x EPYC 9654), from the read-outs of the main session in
  `exec/results/intel-amd-followup-20261203/andoria-07/hello/`.

**What ran.** No block failed. One scan was cut, as the table says.

| Block (start command) | Time | Runs | State |
|---|---|---|---|
| Mirror of chain 4 (`icap/h3b35.sh h4`, chain h4, `FORCE_GAP=50us`, `BUDGET=450`) | 02:16:36 to 02:24:31 | gap probe and 18 scans | exit 0 each. The last scan of the list, `h4-c0-all`, was skipped at the stop time |
| Extra list `icap/list-3b35-h4x.txt` (chain h4x) | 02:24:31 to 02:26:34 | 5 scans | exit 0 each |
| kvmini (`hello/kvmini-3b35-1.sh`, block `k3`) | 02:27:13 to 02:27:33 | 10 runs | all on 1 GiB pages |
| Level 3 scans of `hello/list-3b35-h3.txt` (chain h3) | 02:27:34 to 02:32:27 | 12 scans | exit 0 each |
| Matched-rate test (`hello/kvmini4-3b35-3.sh`, block `m4`) | 02:36:58 to 02:37:53 | placement check and 39 runs | 0 with a problem, all on 1 GiB pages |
| Two repeats of the scan `h4-c50-all` (`icap/list-3b35-h4r.txt`, block `r5`) | 02:43:09 to 02:44:00 | 2 scans | exit 0 each |
| Frequency look (`icap/freq-look.sh`, block `r5`, not a timed run) | 02:44:00 to 02:44:16 | 1 load run, 3 samples | exit 0 |

- The binary of chain 4 on the machine had the recorded sha256 `2fcfa3ff7ebd835f`. Its self-test passed.
- The main thread of kvmini and of kvmini4 waits in a spin loop. The start pins it to our side CPUs 72-74 with
  `taskset`. The worker threads pin themselves to the CPUs of the list. kvhello sleeps while it waits, so its
  chains start without a pin, as on the AMD machine.
- Load looks (10 s samples) before the blocks at 02:16:22, 02:26:58, 02:36:45 and 02:42:53: socket 0 was 42.4 to
  42.5 % busy (61 CPUs above 50 %, three rinzler processes of the account disagg). Socket 1 was 0.1 % busy. Our
  CPUs were 0.0 to 0.1 % busy. Files `load-snapshot-20261204-*.txt`. The look before each of the 35 scans gave a
  mean of 0.00 to 0.67 % for our CPUs (files `hello/facts-*.txt`).
- Gap probe of chain h4 with the gap 50 us (given by `FORCE_GAP`, as the AMD run picked it): a later visit takes
  29,708 ticks and a first visit 31,100 ticks, with 3.33 visits per job. The target band from tron on the AMD CPU
  is 13,600 to 14,150 and 24,900 to 25,400 ticks. The Intel values are outside the band. The wait of the job mode
  is PAUSE, as the Intel CPU has no `rtm` flag. File `hello/gapprobe-h4-g50us.txt`.

**Why the CPUs 96-119 are the fair mirror of the AMD layout.**

- The AMD layout has 24 threads as 2 per third-level cache group. One group is 8 cores with 32 MiB. That is 16 MiB
  of third-level cache per busy thread.
- The Intel socket has one third-level cache of 432 MiB for its 72 cores. The CPUs 96-119 are 24 cores of our
  socket, one thread per core, with idle sibling threads. That is 18 MiB per busy thread while the rest of the
  socket is idle.
- With 48 threads (CPUs 96-143) the Intel number is 9 MiB per busy thread. The AMD layout with 4 per group has
  8 MiB.
- One way of the first-level data cache holds 4,096 bytes on both CPUs (Intel: 48 KiB, 12 ways, 64 sets).
- The K and V rows lay on 1 GiB pages. Evidence: the map lines of every scan file say
  `KernelPageSize: 1048576 kB`, and no kvmini or kvmini4 run printed the warning for missing 1 GiB pages.
- The pages of kvmini4 came from memory node 1, the node of our CPUs. Evidence: in the placement check of the
  matched-rate test the free 1 GiB pages of node 1 fell from 240 to 237 while one 24-thread run was active, and
  node 0 stayed at 208. For kvhello the node was not read during a run. Its worker threads fill their rows
  themselves on their pinned CPUs (first touch, `hello/kvhello.c` line 1286), as the threads of kvmini4 do.

**Result 1: the mirror of chain 4.** No scan has a slow setting. Files `hello/scan-h4-w.txt`, `scan-h4-all.txt`
(with `.json`), `table-h4-w.txt`, `table-h4-all.txt`, and `compare-h4-intel-amd.txt` (tool `icap/h4_compare.py`).

| Scan (24 threads when not said) | Intel: median visit | Intel: fastest to slowest setting | Intel: slow settings | AMD: median visit | AMD: fastest to slowest | AMD: slow settings |
|---|---|---|---|---|---|---|
| Level 4, scan w (`h4-a-w`) | 11,032.1 ns | -0.07 to +0.14 % | 0 | 5,712.9 ns | -0.87 to +6.14 % | 13 |
| Level 5, scan w (`h4-b-w`) | 10,991.5 ns | -0.11 to +0.23 % | 0 | 5,757.0 ns | -0.75 to +5.95 % | 14 |
| Level 6, gap 50 us, scan w (`h4-c50-w`) | 11,208.8 ns | -0.12 to +0.15 % | 0 | 6,306.9 ns | -1.36 to +16.42 % | 21 |
| Level 4, scan all (`h4-a-all`) | 11,044.5 ns | -0.05 to +0.20 % | 0 | 5,716.3 ns | -0.47 to +7.64 % | 15 |
| Level 5, scan all (`h4-b-all`) | 11,026.5 ns | -0.10 to +0.35 % | 0 | 5,769.5 ns | -0.36 to +6.88 % | 13 |
| Level 6, gap 50 us, scan all (`h4-c50-all`) | 11,206.2 ns | -0.21 to +0.36 % | 0 | 6,272.1 ns | -0.48 to +17.87 % | 18 |
| Level 6, 48 threads, scan w (`h4-t48-w`) | 11,703.5 ns | -0.12 to +0.14 % | 0 | 9,792.9 ns | -0.44 to +5.25 % | 10 |
| Level 4, 48 threads, scan w (`h4-x48-w`) | 11,238.8 ns | -0.06 to +0.07 % | 0 | no scan of this name | | |
| Level 3, scan w (`h4-x3-w`) | 10,686.8 ns | -0.10 to +0.11 % | 0 | no scan of this name | | |
| Level 4, 4 KiB pages, scan w (`h4-x4k-w`) | 11,204.5 ns | -0.35 to +0.52 % | 0 | no scan of this name | | |
| Level 4, 12 threads, scan w (`h4-x12-w`) | 11,275.7 ns | -0.13 to +0.26 % | 0 | no scan of this name | | |
| Level 4, 1 thread, scan w (`h4-x1-w`) | 10,354.5 ns | -0.07 to +0.31 % | 0 | no scan of this name | | |

- Row `h4-a-w` in parts: the Intel row loop takes 5,565.3 ns and the softmax part 5,371.5 ns. The AMD numbers are
  3,022.2 and 2,608.2 ns. The mean half width of the Intel interval is 0.12 % (AMD 0.20 %).
- Correlation of the Intel curve of `h4-a-w` with the AMD curve of the same scan: -0.307 over 64 offsets. With
  tron's own scan (`es-G-scan.txt`, 32 offsets): -0.496 for the visit time and -0.534 for its row loop part. The
  AMD curve has +0.844 with tron's scan.
- Over all 35 Intel scans of this section the 105 correlation values lie between -0.536 and +0.646, with both
  signs. The Intel curves are flat inside their intervals, so these values show no shape that the two CPUs share.
- The other 11 scans of chain h4 (`h4-d-*`, `h4-c0-w`, `h4-t48-all`, `h4-t16-w`, `h4-bx-w`, `h4-bc-w`, `h4-cf-w`,
  `h4-cr-w`, `h4-c2s-w`, `h4-c200-w`) have no slow setting either. Their largest value is +0.39 % (`h4-c200-w`,
  interval 0.67 %).
- The job mode scans also print the time of one job (the layer time of kvhello). No setting is slow there. Two
  scans have 5 fast settings each (`h4-d-w`: down to -2.07 %, `h4-t48-w`: down to -1.40 %).

**Result 2: kvmini and the level 3 scans.** Files `hello/kvmini-run1.txt`, `kvmini-run1.table.txt` (tool
`icap/kvmini_table.py`), `scan-h3-w.txt`, `scan-h3-all.txt`.

| kvmini run (W at 3,008 against 1,600) | Row loop, W at 1,600 | Softmax part, W at 1,600 | Visit, W at 1,600 | Visit difference (standard error) |
|---|---|---|---|---|
| 24 threads, run 1 | 5,459.6 ns | 5,207.2 ns | 10,666.8 ns | +1.4 ns = +0.01 % (0.02 %) |
| 24 threads, run 2 | 5,557.8 ns | 5,266.4 ns | 10,824.2 ns | -4.0 ns = -0.04 % (0.04 %) |
| 24 threads, run 3 | 5,500.8 ns | 5,219.8 ns | 10,720.6 ns | -2.3 ns = -0.02 % (0.03 %) |
| Control: W at 1,600 on both sides, 24 threads | 5,452.8 ns | 5,178.8 ns | 10,631.5 ns | -10.2 ns = -0.10 % (0.02 %) |
| Prefetch request 8 rows ahead, 24 threads | 5,340.8 ns | 5,078.3 ns | 10,419.1 ns | -0.2 ns = -0.00 % (0.02 %) |
| 1 thread (CPU 96) | 5,258.3 ns | 4,509.1 ns | 9,767.4 ns | -10.5 ns = -0.11 % (0.10 %) |
| 12 threads (CPUs 96-107) | 5,667.5 ns | 5,255.2 ns | 10,922.6 ns | -1.2 ns = -0.01 % (0.02 %) |
| 36 threads (CPUs 96-131) | 5,443.9 ns | 5,218.3 ns | 10,662.2 ns | -5.6 ns = -0.05 % (0.02 %) |
| 48 threads (CPUs 96-143), run 1 | 5,666.1 ns | 5,407.6 ns | 11,073.8 ns | +2.8 ns = +0.03 % (0.03 %) |
| 48 threads (CPUs 96-143), run 2 | 5,553.8 ns | 5,345.7 ns | 10,899.5 ns | -5.7 ns = -0.05 % (0.03 %) |

- AMD numbers from the message of the main session: with 24 threads the visit differs by +2.33, +2.12 and +2.46 %,
  and the row loop by +131.5, +129.3 and +136.8 ns.
- The Intel differences of the three runs (-0.04 to +0.01 %) are smaller than the difference of the control run
  (-0.10 %), which has the same offset on both sides.
- Regime difference: with 24 threads the Intel row loop takes 5,460 to 5,558 ns, and the AMD row loop 3,327 to
  3,351 ns. That is 1.63 to 1.67 times the AMD time. The Intel softmax part takes 5,207 to 5,266 ns, and the AMD
  one 2,675 to 2,686 ns (1.94 to 1.97 times).
- The 12 level 3 scans (24, 12, 36 and 48 threads, scan w and scan all, S alone, S and Q at 512, the prefetch
  request, S and W together) have no slow setting. Their values lie between -0.15 and +0.19 %.

**Result 3: the matched-rate test.** Design and rule of the main session (`README.md`, rows of 02:31 UTC): the
Intel CPU shows the effect when a valid build has its default pair (W at 64 against 1,088) at +1.0 % or more in
both runs. It shows no effect when all pairs and all scan offsets are inside ±0.5 %. Between the two the result is
open. Valid builds are those that show the effect on the AMD CPU: h16, h8 and h4. Files `hello/kvmini4-run3.txt`,
`kvmini4-run3.table.txt` (one line per run) and `kvmini4-run3.json`.

| Build, 24 threads on CPUs 96-119 | Row loop, W at 64 / 1,088 | Softmax part, W at 64 / 1,088 | Visit difference (standard error) | AMD: row loop with W at 1,088 | AMD: visit difference |
|---|---|---|---|---|---|
| h16, run 1 | 5,660.0 / 5,657.1 ns | 5,382.1 / 5,387.3 ns | -2.4 ns = -0.02 % (0.02 %) | 3,263 ns | +5.03 % |
| h16, run 2 | 5,670.1 / 5,669.5 ns | 5,381.3 / 5,387.1 ns | -5.2 ns = -0.05 % (0.02 %) | | +5.75 % |
| h8, run 1 | 3,353.2 / 3,356.6 ns | 3,219.7 / 3,223.3 ns | -6.9 ns = -0.11 % (0.02 %) | 2,738 ns | +10.95 % |
| h8, run 2 | 3,318.4 / 3,322.1 ns | 3,178.3 / 3,181.6 ns | -6.9 ns = -0.11 % (0.02 %) | | +11.32 % |
| h4, run 1 | 2,506.1 / 2,514.4 ns | 2,148.3 / 2,155.7 ns | -15.7 ns = -0.34 % (0.05 %) | 2,660 ns | +2.68 % |
| h4, run 2 | 2,512.9 / 2,516.1 ns | 2,172.2 / 2,174.6 ns | -5.6 ns = -0.12 % (0.05 %) | | +2.99 % |

- Read rate: the Intel row loop of h8 (3,322 and 3,357 ns) is 2 to 3 % above the AMD time of h16 (3,263 ns). The
  Intel row loop of h4 (2,514 and 2,516 ns) is 5.4 to 5.5 % below the AMD time of h4 (2,660 ns). By the note of the
  main session the AMD row loop cannot go below about 2,650 ns. So the Intel builds h8 and h4 enclose the AMD range of 2,660 to
  3,263 ns.
- Short scan, 12 offsets of W each against 1,088, 24 threads: h8 from -0.15 to +0.13 % (-10.0 to +8.6 ns). h4 from
  -0.27 to -0.02 % (-12.5 to -0.9 ns). The largest standard error is 0.09 %.
- 48 threads on CPUs 96-143: h16 +4.8 ns = +0.04 %, h8 +4.5 ns = +0.07 %, h4 +2.8 ns = +0.05 %. Row loop with W
  at 1,088: 5,698, 3,542 and 2,810 ns.
- Check sums: the six values of h16, h8 and h4 (24 and 48 threads) equal the AMD values (5.76513e+06, 5.7558e+06,
  5.77755e+06, 1.16053e+07, 1.15672e+07, 1.15716e+07).
- Load: the look at 02:36:45 is in the list above. Load average 61.28 at the start and 76.23 at the end.
- Verdict by the rule: all 33 runs of the valid builds are inside ±0.5 % (-0.34 to +0.13 %). So the Intel CPU
  shows no effect at the matched rate.
- Part 4 of the script ran without waiting for its condition, at a cost of 6 runs of about 1 s. It uses two more
  builds, made at the desk with the build line of the main session and gcc 11.4.0: `hello/kvmini4.h2` (sha256
  `c79f211a6de37ef4`) and `hello/kvmini4.h1` (`09e8923033660d04`). The same desk build gives the sha256 values of
  h16, h8 and h4 bit for bit. Results: h2 +0.08 and -0.15 % (row loop 2,092 and 2,070 ns), 48 threads -0.27 %.
  h1 -0.28 and -0.12 % (row loop 1,660 and 1,700 ns), 48 threads -0.19 %. These two builds have no validity run
  on the AMD CPU, so they do not enter the verdict.
- The numbers of kvmini and kvmini4 are means over all threads. Two of the 24 threads run on faster CPUs (result
  4). est.: the 22 other threads have a row loop about 2.3 % above the printed mean.

**Result 4: four of our 48 worker CPUs run faster, and the other 44 run at the base frequency.**

- In 31 of 31 scans that hold them, the CPUs 108, 109, 126 and 127 run a visit in 0.70 to 0.76 times the time of
  the median thread. Example `h4-a-w`: 8,181 and 8,281 ns on the CPUs 109 and 108, against 11,336 ns for the
  median thread. The 12-thread scans (CPUs 96-107) have no fast thread.
- Frequency look at 02:44:04, 02:44:08 and 02:44:12, with kvhello level 4 on all 48 CPUs as the load (file
  `hello/freq-look.txt`, sysfs value `scaling_cur_freq`): 44 CPUs read 2.699945 to 2.700027 GHz in all three
  samples. The CPUs 108, 109, 126 and 127 read 4.34 to 4.40 GHz in the first sample and 3.99 to 4.32 GHz in the
  two later ones.
- The frequency settings in sysfs are equal for all 48 CPUs (look of 02:36:44, file
  `look-20261204-0236-before-m4.txt`): driver intel_pstate in active mode, governor performance, range 0.8 to
  4.4 GHz, base frequency 2.7 GHz, `no_turbo` 0.
- Why only four CPUs go above the base frequency: `Insufficient data`. The speed-select state of the machine
  (`intel-speed-select --info`, needs root) or the firmware settings would resolve it.
- Meaning for this record: a pair of runs on the same CPUs stays valid. The absolute times of the Intel CPU in
  this record are times at 2.7 GHz for 44 of 48 worker CPUs.

**Result 5: read-out per CPU group. This is an observation outside the planned read-out.** Tool
`icap/h4_by_cpu.py` applies the rule to a subset of the worker CPUs. Files `hello/table-fast-cpus-w.txt` and
`table-fast-cpus-all.txt`.

- The 44 CPUs at the base frequency: no slow setting in any of the 31 scans. The largest value on 1 GiB pages is
  +0.41 %.
- The fast CPUs alone: no slow setting in the 21 scans that move W alone, and none in the scan that moves S and W
  together. The largest value on 1 GiB pages is +0.88 % with an interval of 0.84 % (two threads give wide
  intervals).
- One setting is slow for the CPUs 108 and 109 alone: scan `h4-c50-all` (level 6, S, Q and W together at offset
  3,904). First run: +2.74 % (interval 0.81 %), with +255 ns in the row loop. Repeat 1 (`h4-r2-c50-all`): +3.17 %
  (0.69 %), with +285 ns in the row loop. Repeat 2 (`h4-r3-c50-all`): -0.21 % (1.31 %). So the setting is slow in
  2 of 3 runs.
- The other 22 CPUs have at most +0.38 % in these three runs. Their curves repeat between the runs (correlations
  0.76, 0.55 and 0.52 over 64 offsets): the offsets 3,968 and 4,032 are +0.27 to +0.38 % slower, with +27 to
  +38 ns in the row loop in the first two runs. That is below the 1.0 % limit of the rule.
- What this observation is: one setting, on two threads, in the scan that moves all three arrays, in 2 of 3 runs.
  The AMD effect shows at 13 to 21 offsets of W alone in the read-out over all threads. The cause of the Intel
  observation is not known: `Insufficient data`. More repeats of this scan with the counters open would resolve it.

### "And do the same capture on Intel, and we do not see it."

The capture on the Intel CPU did not run. `kernel.perf_event_paranoid` was 4 at 02:16:22, 02:36:44 and 02:45:53.
The capture needs 1 or lower. It waits for jhan's command `sudo sysctl -w kernel.perf_event_paranoid=1`, and after
the capture `sudo sysctl -w kernel.perf_event_paranoid=4`. No perf command ran, and the staging script
`icap/icap-stage.sh` did not run. The prepared design is in `intel-capture.md`.

### Cleanup and state of delphi-3b35 at 02:45:54 UTC

- Removed: our four huge page files `/dev/hugepages/slice-4-of-8` to `slice-7-of-8` (4 GiB each, made by the
  engines of the queue). kvhello left no file. The list of huge page files equals `hugepages-before.txt`: four
  files of the account disagg. Free 1 GiB pages: 208 on node 0 and 256 on node 1. File `cleanup-20261204-0245.txt`.
- Processes of ours: none. Mounts of ours: none. File `left-20261204-0245.txt`.
- Left on the local disk: `/var/tmp/jhan/intel-amd-followup-20261203` (7.9 MB: scripts, binaries, lock files) and
  the build trees `/var/tmp/jhan/l2-arm-B`, `-E`, `-F`, `-M` and `-S`.
- Load (10 s sample): load average 64.80. Socket 0 42.5 % busy by the three rinzler processes of the account
  disagg (61.63 CPUs). Socket 1 0.2 %. Our CPUs 0.4 %. Our four FPGA cards are not open. File
  `load-snapshot-20261204-0245-end.txt`.
- This work changed no kernel setting on the machine.

### What these runs cover of the Intel against AMD question, and what they do not

- Covered: the two CPUs behave differently under the same test program. kvhello level 4 with the same binary and
  options has 13 slow offsets of W on the AMD CPU (up to +6.14 %) and none on the Intel CPU (at most +0.14 %).
  kvmini4 at the same read rate of the K rows has +2.68 to +11.32 % on the AMD CPU and -0.34 to -0.02 % on the
  Intel CPU.
- Not covered: which feature of the two CPUs makes the difference. No run of this section names it.
- Not covered: the same statement for tron itself at the matched rate. The tron result of this record is the
  queue fq (sections above).
- Not covered: the counter capture on the Intel CPU (not run).


## Matched-load test on delphi-3b35 (2026-12-04 03:27:08 to 03:28:54 UTC)

Order of the main session (message of about 03:16 UTC), in its words: "One more short block on delphi-3b35: the
matched-load test, script hello/kvmini4-3b35-5.sh (I wrote it; please read it, fix anything that breaks your
conventions, then start it through your icap wrapper as you did for m4)." Its four parts are the subtitles below.
All files are in `exec/results/intel-amd-followup-20261203/delphi-3b35/` (below: RD). All times are UTC.

**Short version.** The test did not reach the matched load. In no step did the Intel lab visit take more than
1.40 times the visit without load, and the rule asks for 1.5 times. So by the rules that the main session fixed
before the run, this test says nothing new about the Intel CPU.

**Words used in this section.**

- **Lab thread**: a thread of the lab program kvmini4 (defined in the section above). **kvmini4.pt**: kvmini4 with
  one output line for each thread, 16 query rows. **kvmini4.h8, kvmini4.h4**: kvmini4 with 8 and 4 query rows.
- **Stream thread**: a thread of the program membw (`exec/amd-regress-20261127/membw.c`, binary `membw.v3`). It
  reads its own 48 MiB buffer of ordinary memory again and again for 8 s. It is the memory read load.
- **Second hardware thread**: the second logical CPU of a core. For our cores 96-143 it is the CPU number of the
  core plus 144.
- **Load factor**: the lab visit time with W at offset 1,088 under the stream load, divided by the same time
  without load (same build, same lab CPUs).
- **Pair difference**: the visit time with W at the first offset minus the visit time with W at 1,088, in percent
  of the second. **SE**: the standard error of that difference over 30 rounds.
- **Account**: a Linux user. **disagg**: the account of the other user of this machine. **platformd**: the account
  of the service that manages the engines.

**Rules (README.md row of 03:13 UTC, fixed by the main session before the run).**

- Matched load: the load factor is 1.5 or more.
- Effect on Intel: a pair difference of +3 % or more with a standard error below a third of it.
- No effect: the pair difference is inside ±1 %. Between the two: no verdict.
- If no step reaches the load factor 1.5, the test did not reach the matched load and says nothing new.

### "1. Your usual look before ... Do not start if anything of another account runs on CPUs 96-143 or their second hardware threads."

- Load (10 s sample at 03:25:58): load average 63.06. Socket 0 was 42.5 % busy by the three rinzler processes of
  the account disagg (61.59 CPUs). Socket 1 was 0.1 % busy. Our worker CPUs were 0.0 % busy. File
  `load-snapshot-20261204-0325-before-m5.txt`.
- New read-only check `icap/our-cpus-check.py` (wrapper mode `chk`, 5 s sample). It ran at 03:26:11 and again at
  03:27:01 as the last step before the start. Both runs said START OK. Files
  `our-cpus-check-20261204-0325-before-m5.txt` and `our-cpus-check-20261204-0326-gate-m5.txt`.
- Second hardware threads of the cores 96-143: the CPUs 240-287. All 96 CPUs are on socket 1 and on memory node 1.
- Busy share of these 96 CPUs at 03:27:01: 0.05 % as a mean, 1.39 % on the busiest one (CPU 266). Programs of
  other accounts used 0.034 CPUs there (one program, platformd). Kernel threads used 0.020 CPUs.
- Free memory of memory node 1: 212.2 GiB. Free 1 GiB pages: 208 (node 0) and 256 (node 1).
- Transparent huge pages are set to "madvise" on this machine, and `membw.c` has no madvise call. So the stream
  buffers lie on 4 KiB pages. This is derived from the setting and the source. It was not read from the process.
- `kernel.perf_event_paranoid` = 4.
- Affinity of the other account. The three rinzler processes have 61 threads that used 0.1 CPU or more. These are
  pinned to CPUs of socket 0, and no CPU of our set is in their lists. But each rinzler process also has 24
  threads that may use all 288 CPUs (affinity list 0-287). Several of these 72 threads ran last on CPUs of our set
  (CPUs between 100 and 124 and between 245 and 276). They used 0.000 CPUs in each of the three 5 s samples. Since
  their start they used 54 to 180 s of CPU time for each process (0.00007 to 0.00019 CPUs as a mean over 223 to
  258 hours). The load snapshot prints "process_affinity=27-34,75-82" for these processes. That is the list of the
  main thread only (the tool reads it with `taskset -cp` for the process number).
- The 112 threads of platformd may also use all 288 CPUs. They used 0.020 to 0.034 CPUs on our set.
- My reading of the rule "do not start if anything of another account runs on these CPUs": no start when a CPU of
  the set is more than 2 % busy, when programs of other accounts use more than 0.05 CPUs on the set, or when a
  thread of another account with 0.1 CPU or more may use a CPU of the set. By this reading the start was allowed.
  The sleeping threads without a pin are reported here and do not block the start.

### "2. Start the script through your wrapper; no side command on the lab or stream CPUs while it runs"

- Start: `icap/h3b35.sh m5` at 03:27:07 (new wrapper mode). The script ran detached and pinned to our side CPUs
  72-74, because the main thread of kvmini4 waits in a spin loop. The lab threads and the stream threads pin
  themselves. File `start-m5-20261204-0326.txt`.
- Run: 03:27:08 to 03:28:54, 19 of 19 steps, no PROBLEM line, every lab run on 1 GiB pages. No command of mine
  went to the machine during the run. File `hello/kvmini4-run5.txt`, end marker `hello/kvmini4-run5.done`.
- Changes in the script before the run (two, both small):
  - Every step writes one line "step times" with four clock times of `date -u`: start of the stream program,
    start and end of the lab run, end of the stream program.
  - Two steps without load at the end: 8 query rows and 4 query rows with 12 lab threads. Without them the two
    loaded steps with 8 and 4 query rows and 12 lab threads had no load factor of their own. So the script has
    19 steps in place of 17.
- The step times show that every lab run lay inside the read phase of the stream threads. The read phase began
  at least 1.28 s before each lab run. The stream program ended 4.39 to 5.31 s after each lab run. A lab run
  under load took 1.41 to 2.23 s.

### "3. After the .done marker: read-out, the look after ... result per step ... the verdict by the rules, and anything unexpected"

Read-outs: `hello/kvmini4-run5.table.txt` and `hello/kvmini4-run5.json` (tool `icap/m5_table.py`), and
`hello/kvmini4-run5.readout.txt` (tool `hello/kvmini4_pt_read.py` of the main session).

Lab CPUs: 96-119 (24 lab threads) or 96-107 (12 lab threads). Stream CPUs: 120-143 (24 stream threads), 108-143
(36), and with their second hardware threads 48 and 72 stream threads. Visit times are in ns with W at 1,088.

| Step | Query rows | Lab threads | Stream threads | W pair | Visit without load | Visit under load | Load factor | Pair difference (SE) | Stream, GB/s per thread |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 16 | 24 | none | 64 vs 1,088 | 10,906.8 | | | +0.09 % (0.03) | |
| 2 | 16 | 24 | 24 | 64 vs 1,088 | | 11,624.4 | 1.07 | +0.10 % (0.04) | 12.49 |
| 3 | 16 | 24 | 48 | 64 vs 1,088 | | 11,940.5 | 1.10 | +0.08 % (0.05) | 6.46 |
| 4 | 16 | 12 | none | 64 vs 1,088 | 10,929.0 | | | +0.05 % (0.01) | |
| 5 | 16 | 12 | 36 | 64 vs 1,088 | | 12,212.1 | 1.12 | +0.12 % (0.06) | 12.42 |
| 6 | 16 | 12 | 72 | 64 vs 1,088 | | 12,386.0 | 1.13 | +0.15 % (0.03) | 6.52 |
| 7 | 16 | 12 | 72 | 1,088 vs 1,088 (control) | | 12,496.3 | 1.14 | -0.03 % (0.04) | 6.52 |
| 8 | 16 | 12 | 72 | 2,560 vs 1,088 | | 12,488.8 | 1.14 | +0.17 % (0.05) | 6.52 |
| 9 | 16 | 12 | 72 | 0 vs 1,088 | | 12,386.0 | 1.13 | +0.24 % (0.02) | 6.52 |
| 10 | 8 | 24 | none | 64 vs 1,088 | 6,757.3 | | | -0.01 % (0.06) | |
| 11 | 8 | 24 | 48 | 64 vs 1,088 | | 8,200.3 | 1.21 | -0.04 % (0.04) | 6.46 |
| 12 | 8 | 12 | 72 | 64 vs 1,088 | | 8,841.3 | 1.32 | +0.10 % (0.04) | 6.52 |
| 13 | 4 | 12 | 72 | 64 vs 1,088 | | 6,554.0 | 1.40 | +0.10 % (0.05) | 6.52 |
| 14 | 16 | 12 | 72 (repeat of step 6) | 64 vs 1,088 | | 12,634.6 | 1.16 | +0.18 % (0.05) | 6.52 |
| 15 | 16 | 24 | none (at the end) | 64 vs 1,088 | 10,765.4 | | | +0.00 % (0.03) | |
| 16 | 8 | 12 | none (added) | 64 vs 1,088 | 6,698.3 | | | -0.03 % (0.07) | |
| 17 | 4 | 12 | none (added) | 64 vs 1,088 | 4,696.5 | | | -0.13 % (0.03) | |
| 18 | | none | 24 on 120-143, alone | | | | | | 12.43 (298.4 GB/s in all) |
| 19 | | none | 48 on 96-143, alone | | | | | | 10.75 (515.8 GB/s in all) |

The reference of the steps 2 and 3 is the mean of the steps 1 and 15 (10,836.1 ns). The reference of the steps 5
to 9 and 14 is step 4. The reference of step 11 is step 10, of step 12 step 16, of step 13 step 17.

**Verdict by the rules.**

- No step reached the load factor 1.5. The largest factor is 1.40 (step 13: 4 query rows, 12 lab threads, 72
  stream threads). With 16 query rows the factors are 1.07 to 1.16.
- So the test did not reach the matched load. By the rules it says nothing new.
- For the record, with no verdict attached: the 10 pair differences under load are -0.04 to +0.24 %. The control
  (W at 1,088 against 1,088) is -0.03 %.

**Unexpected.**

- The second hardware threads add little stream load. 48 stream threads on 24 cores read 310.2 GB/s in all, and
  24 threads on the same cores read 299.8 GB/s (+3.5 %). 72 threads on 36 cores read 469.6 GB/s, and 36 threads
  read 447.2 GB/s (+5.0 %).
- The stream threads did not slow each other in the lab steps. One stream thread read 12.49 GB/s with 24 stream
  threads, 12.42 GB/s with 36, and 12.43 GB/s in the run alone. With 48 stream threads alone on all our cores one
  thread read 10.75 GB/s (515.8 GB/s in all). So the read load of the lab steps (300 to 470 GB/s) stayed below
  the largest read rate that this test measured on the socket.
- With 16 query rows both parts of the visit grew alike under load: the row loop by 1.06 to 1.16 times, the
  softmax part by 1.09 to 1.15 times. With 8 and 4 query rows the row loop grew more (1.28 to 1.50 times) than
  the softmax part (1.14 to 1.27 times).
- The two runs without load with 24 lab threads differ by 1.3 % (10,906.8 ns at the start, 10,765.4 ns at the
  end).
- The fast CPUs 108 and 109 (section above) are lab CPUs in the steps with 24 lab threads. Their visit without
  load is 8,169 ns, against 11,156 ns for the other 22 lab CPUs. Their pair differences are -0.30 to +0.39 %. In
  the steps with 12 lab threads all four fast CPUs carry stream threads.
- The affinity finding of part 1: 72 sleeping rinzler threads of the account disagg may use our CPUs.
- Not measured: the CPU frequency of the lab CPUs during the steps. `Insufficient data` on the share of the load
  factor that a frequency change makes. A frequency read during a loaded step (as `icap/freq-look.sh` does) would
  resolve it.

**Look after (03:29:29 to 03:29:46).**

- Processes of ours: none. Free 1 GiB pages: 208 (node 0) and 256 (node 1), as before the run. The program
  mapped its 1 GiB pages without a file, so no huge page file of ours exists.
- Load (10 s sample): load average 88.59 as the 1-minute value. The value is still high from our own run, which
  had up to 84 busy threads on the lab and stream CPUs until 03:28:54. Socket 0 was 42.5 % busy (disagg, 61.58 CPUs). Socket 1 was 0.1 %
  busy. Our worker CPUs were 0.0 % busy. Files `load-snapshot-20261204-0329-after-m5.txt` and
  `our-cpus-check-20261204-0329-after-m5.txt`.
- `kernel.perf_event_paranoid` = 4 (read at 03:26:11, 03:27:01, 03:27:07 and 03:29:29).
- Left on the local disk: the binaries `kvmini4.pt` and `membw.v3` and the 84-byte file `m5.out` in
  `/var/tmp/jhan/intel-amd-followup-20261203/hello`.

### What this block covers of the Intel against AMD question

- Not covered: a proved difference between the two systems under a matched load. The Intel lab threads were
  slowed by 1.40 times at most, and the AMD effect was measured at 1.5 and 2.2 times.
- Unchanged: the coverage statement of the section above.

## Part 3: the arrays of the AMX code (queues aq and aq2; design fixed 2026-12-04 17:54 UTC, before the first run)

### jhan's question of 2026-12-04, word for word

> i am confused at this, `The arrays of the AMX code path were not moved`. You meant you did moving it during the
> A/B tests, but did not move it in product code through git push/merge, correct?

Answer: no. The A/B test of part 2 moved the score array of the dot-product loop only (switch
`TRON_PROBE_S_OFFSET` of probe build Y). With AMX on, a full and fully visible KV page goes to the AMX code
(`apply_dense_amx_page`), which returns before the dot-product loop. The AMX code worked on 96.28 % (4 users) and
96.31 % (16 users) of the key tokens. The test did not move its own work arrays, and their offsets were not read.
One of them does not stand at one place: the packed query Q lies on the heap, and the allocator gives the vector of
each worker an offset of its own (measured in the nightly build y, see part 3; sentence corrected 19:01 UTC).
Product code is not involved. Part 3 does the missing part of item 3 ("this is a worthy test").

### Words used in part 3

- **AMX code**: the code path of tron that handles a full, fully visible KV page (64 key tokens) with AMX.
- **Test build YA (arm YA)**: probe build Y (commit `8ea3868a3f`) plus the patch `build-ya.patch` (160 changed
  lines, not committed). It gives each of the five work arrays of the AMX code a switch for its offset.
- **Test build YB (arm YB)**: the second form of that test build (patch `build-yb.patch`, 166 added and 13 removed
  lines, not committed). The queues aq and aq2 run YB. The section "Changes after the review of the patch" says
  what differs from YA. Where the text below says "build YA", the same holds for build YB.
- **Placement**: one offset for each of the five arrays. **Placement 0**: one placement drawn at random, the base
  of the scan.
- **Kernel time**: the time inside the attention kernel for each key token of the CPU, in ticks of the CPU clock,
  from tron's own timers (both code paths together).

### The five work arrays of the AMX code (source of commit `8ea3868a3f`)

| Letter | Array | Where it lives | Size | Written by | Read by | Switch of build YA |
|---|---|---|---|---|---|---|
| Q | the packed query (`attn_accum::amx_qpack`) | heap | 4,096 bytes | the packer, once per token and call | the first AMX kernel (tile loads) | `TRON_PROBE_AMX_Q_OFFSET` |
| T | `s_transposed`, the scores as the tiles store them | stack of `qk_rowmajor_128x4` | 4,096 bytes | 4 tile stores | the transpose step | `TRON_PROBE_AMX_T_OFFSET` |
| S | `s_pages` of `apply_dense_amx_page`, the scores | stack | 4,096 bytes | the transpose step, then the softmax step | the softmax step, then the second AMX kernel | `TRON_PROBE_AMX_S_OFFSET` |
| P | `P`, the weights as bf16 | thread-local of `weights_times_v_128x4` | 2,048 bytes | the conversion step | the second AMX kernel (tile loads) | `TRON_PROBE_AMX_P_OFFSET` |
| O | `amx_o`, the output of the second AMX kernel | stack | 8,192 bytes | 8 tile stores | the update of the running sums | `TRON_PROBE_AMX_O_OFFSET` |

Not movable in build YA: the K rows and the packed V data (storage of the KV pages), the running sums of the
softmax (heap), and three arrays of 16 values each on the stack.

### How build YA moves an array, and how a run proves it

- Each array lives in a buffer that is larger than the array. The buffer starts at a memory page boundary (stack
  and heap), or the code rounds up to one (thread-local). The switch sets the distance from that boundary: a
  multiple of 64 from 0 to 4,032, default 2,048.
- No stack frame and no thread-local block depends on a switch value. So a switch moves its own array and no other.
- The build writes one line with the five switch values at its start. Each thread writes the address of each array
  at its first use. The read-out compares these addresses with the switches for every run.

### Design

- Machine delphi-3b35, our half (instance 1,2), AMX on in every run, tron's timers on (`TRON_ATTN_STATS=1`).
- Cells: T (Muse Glimmer 30B, 4 users, prompt 2048, 1,024 generated tokens) and X (the same with 16 users).
- The arrays of the dot-product loop stay in every run where setting B0 of part 2 put them.
- **Part A, the earlier comparison on the array with the same role.** S at offset 512 (setting SA) against S at
  offset 2,304 (setting SB). The four other arrays stand as in placement 0. 6 rounds per cell, 24 runs.
- **Part B, the scan.** 40 placements, drawn with the seed 20261204. Every array takes 40 different offsets of the
  64 possible ones, in a random order of its own. So a slow band of one array that is 3 offsets (192 bytes) wide is
  hit with a chance of 95 %, and combinations of offsets are covered too. Per cell 8 blocks of one run of
  placement 0 and five placements, 96 runs. Both cells use the same 40 placements in different orders.
- **Part C (queue aq2, after the read-out of part B).** Per cell the placement with the highest layer time of the
  scan against the one with the lowest, 6 new pairs, 24 runs. It measures the largest contrast that the scan
  suggests, without the selection of the scan.
- Reference runs: nightly build y in cell H, 3 in queue aq and 1 in queue aq2. (Changed at 20:49 UTC, before the
  first run of the queue aq2: 3 in the queue aq2. See "Changes after the review of the tools of the queue aq2".)
- Run lists: `make-aq-spec.py`. Read-out: `aq-readout.py`. Queue aq has 123 runs, est. 2 hours 50 minutes.
- **Change of 2026-12-04 18:05 UTC, before the first run:** every switch value takes 4 digits in the run lists
  (64 is written 0064, and build YA reads a decimal number). So the environment of the engines has the same
  length (603 characters) in every run of build YA. Reason: the environment lies at the top of the stack of the
  main thread, and its length would have changed with the placement. The runs, their order and the placements did
  not change: with the leading zeros taken out, the new run list `i3b35/specs/aq.spec` (sha256
  `7cc8d2296959558f`) is the list of 17:54 UTC (sha256 `d098bbc48e3b0a65`).

Placement 0: Q 3,968, T 64, S 2,880, P 640, O 1,664. The 40 placements: `make-aq-spec.py placements`.

### Changes after the review of the patch (2026-12-04 18:16 to 18:42 UTC, before the first run of the queue aq)

Three reviewer agents read the patch `build-ya.patch` and the compiled build YA: one for C++ correctness, one for
equal results, one for the validity of the measurement. One more agent per finding tried to refute it. Record:
`build-ya-review.md`. No finding changes a result, and none blocks the runs. Four points changed the plan:

- **Second form of the build (YB).** Build YA gave every packed query a slot of 8,192 bytes of its own. So the
  packs of a batch of N tokens touched 2N memory pages at every Q offset but 0. Build Y stores the packs side by
  side (N or N + 1 pages). Build YB keeps the layout of build Y: a slot is one memory page, pack i starts Q bytes
  into slot i and ends in slot i + 1, and the vector has one slot more than the batch has tokens. The Q switch now
  changes the start offset of the packs and nothing else. Compiled code of the Muse Glimmer function: the slot
  index is multiplied by 4,096 in build YB (`shl r10,0xc`) and by 8,192 in build YA (`shl r10,0xd`).
- **Control of the patch (part D, queue aq2).** Build YB is not a timing copy of build Y at any setting: the
  thread-local block of rinzler grew from 23,793 to 44,449 bytes, the first AMX kernel has about 30 more
  instructions per call (two agents counted 29 and 32), the second has 14 more, the calling function has 13 more
  around the two calls (one agent's count, added 19:01 UTC), and the kernels use the unaligned
  forms of the vector moves. Part D measures the sum of
  these: build YB at the offsets that build Y has (setting DB) against build Y itself (setting DY), 6 pairs per
  cell. Offsets of build Y, read from its compiled code: T 3,968, S 0, O 0, and P 1,472 (est.: thread pointer minus
  12,416 bytes in rinzler, with the thread pointer 2,496 bytes below the top of the thread stack as glibc 2.35
  places it; delphi-3b35 has glibc 2.35). Q has no value to copy (next point), so DB keeps Q 3,968 of placement 0.
  Both sides of a pair get the same environment text: build Y does not read the five new switches.
- **The Q offset of build Y is not one value.** Build Y lets the allocator place the vector of the packs. rinzler
  loads jemalloc 5.2.1 on delphi-3b35, and its build setting `config.cache_oblivious` is true (read on the machine
  at 18:39 UTC). By the rules of that allocator, a request of 16,384 bytes or more starts at a random multiple of
  64 bytes inside a memory page. Build YB gives all workers the same Q offset, so the scan
  shows an effect of the Q offset at its full size, where a nightly build would show the mean over the workers.
  - Measured (added 19:01 UTC, after the start of the queue aq, from a checking agent of the review and my own
    repeat of its read-out; it changes no rule). The run `H__y__p39107` of 2026-12-01 (nightly build y as rinzler,
    4 users, prompt 1024, AMX on) has register samples of the sampler spsample. In the first AMX kernel the CPU
    register rsi holds the Q address up to the instruction `add $0xc00,%rsi`. 49 samples of 30 worker threads lie
    there. They show 25 different Q offsets, all multiples of 64 bytes, none at 0. Each of the 13 threads with two
    or more samples kept one offset.
  - A second table (run `P__m__amxon__default` of 2026-12-01: build M, our build of tron main `d78690dbf6`, as
    runtron, 4 users, prompt 1024, AMX on; I repeated this read-out too): 37 samples of 23 threads, 22 different
    offsets, and 4 threads had two offsets during the run.
  - The read-out tool is `qaddr.py`. Its two outputs are stored as `stored/qaddr-H__y__p39107.txt` and
    `stored/qaddr-P__m__amxon__default.txt` in the results folder.
  - Both builds have the slot type and the allocation call of build Y. Not measured: build Y itself, and 16
    users.
- **The placement of the probe build against the base of the scan (part E, queue aq2).** (Name corrected at 19:12
  UTC: I had written "the nightly-like placement". The offsets of build Y are not the ones of a nightly build, see
  the next subsection.) No placement of the scan has S at offset 0 or T at 3,968, the values of build Y. Part E compares the DB runs of part D with runs of build YB at
  placement 0 (setting E0) in the same rounds, 6 pairs per cell. Order inside a round: DY, DB, E0 or E0, DB, DY.

Notes of the review that change no run and bind the read-out:

- O at offset 0 is the one O setting where the first cache line of `amx_o` is also the place of a 24-byte lookup
  result that every page visit writes and reads before the first kernel. Build Y has the same sharing. In the plan
  it occurs in placement 7 of the scan and in setting DB. If placement 7 stands out, two causes are possible for
  array O: the page boundary and this shared line.
- A change of an offset changes two things together: the distance of the array to the other arrays modulo 4,096
  bytes, and the place where a page boundary cuts the array. One run cannot separate them. If a placement differs
  by the size that counts, the test that separates them adds the same amount to all five offsets.
- A page visit also uses memory that no switch moves: the running output of each head (`v_star`), the K plane and
  the V plane of the page, the running sums `m_star` and `s_star`, and three arrays of 64 bytes on the stack that
  start at offset 0 in every thread. "No placement differs" means: no placement of the five arrays, with these
  objects where the build puts them.
- The read-out now counts a thread once for each array and offset (key: log file, thread id, array, offset). In
  the queues every engine is one process with one model, so the old count gave the same numbers (9 of 9 logs).
- The same-tokens check compares generated tokens, not logits (per-word scores). The review compared the vector
  and tile instructions of both builds and ran the kernel source of both trees on a software model of the tile
  instructions (136 settings, equal output bytes).

Run counts after these changes: queue aq 123 runs as before (run list sha256 `00917a93391dce1b`). Queue aq2 61
runs: part C 24, part D 24, part E 12, and 1 reference run.

### Changes after the reading of the nightly places (2026-12-04 19:12 UTC, during the queue aq, before the first run of the queue aq2)

A checking agent of the review read the Q addresses of a nightly build from register samples that the work of
2026-12-01 had stored. I then read the four other arrays from the same samples. No new run was needed.

- **Source.** Run `H__y__p39107` of 2026-12-01: nightly build y (package `2026.11.26-d78690db`) as rinzler, 4
  users, prompt 1024, AMX on. The sampler spsample stored the CPU registers of every running thread, 160 times, 250
  ms apart. (Corrected at 20:49 UTC: the table holds 96 samples. 160 was the setting of the sampler, and the end
  of the run stopped it earlier.) 71 samples lie in the first AMX kernel and 44 in the second, from 41 worker threads.
- **How an address is read.** The listing of the two kernels shows which register holds which address in which
  range of instructions: Q in rsi and S in rdx at the start of the first kernel, T at the stack pointer of the
  first kernel, O in rbx and S in r15 in the second kernel, P 12,096 bytes below the thread pointer. Tool
  `amx-places.py`, output `stored/amx-places-H__y__p39107.txt` in the results folder.
- **Result: the places in the nightly build y.** T 3,008 (35 threads), S 512 (41 threads), P 1,792 (41 threads), O
  512 (26 threads). Every sampled thread shows the same value. Q differs from worker to worker (25 offsets in 30
  threads, see above). The stack pointer of the calling function stands at offset 3,136 in all 35 threads.
- **What the values mean.** S 512 is the offset of the score array at which the AMD CPU loses time with AMX off.
  The nightly build has T, S and O on the stack, at fixed distances: T = S + 2,496 and O = S, modulo 4,096 bytes. A
  nightly build with another stack position moves the three together (this follows from the frame layout in the
  listing; one stack position was sampled).
- **Correction.** The offsets of build Y (S 0, O 0, T 3,968) are not the ones of a nightly build. Build Y aligns its
  frame to 4,096 bytes for the probe buffers, and the nightly build aligns its frame to 64 bytes. So setting DB is
  the placement of the probe build. I had called it "nightly-like" in this note. Part D (its purpose is the cost of
  the patch) and part E keep their runs and rules.
- **Support for the P value of setting DB.** The thread pointer stands at offset 1,600 in all 55 worker threads of
  the table. The linked rinzler of build Y has P 12,416 bytes below the thread pointer. That gives 1,472, the
  value of setting DB (still est. for build Y: the thread pointer of a run of build Y was not read).
- **New part F (queue aq2): the places of the nightly build against the base placement.** Setting N = build YB with
  T 3,008, S 512, P 1,792, O 512 and Q 3,968 (Q of placement 0, as in the settings DB and E0). It runs in the
  rounds of the parts D and E, 6 runs per cell. Its pairs: N against the E0 run of the same round.
- **New part G (queue aq2): the stack arrays at the slow place against the fast place.** (Wording corrected at
  20:49 UTC: part G is "the nightly layout at two stack positions", and part A is the counterpart of the AMD
  comparison. See the next subsection. Corrected again at 21:18 UTC: the AMD work has two forms of that comparison,
  part G is the counterpart of one and part A of the other. See "Changes after the last verdicts of the tool
  review".) Setting N2 = setting N
  with the three stack arrays moved by 1,792 bytes: T 704, S 2,304, O 2,304. P and Q stay. The move takes the
  score array from 512 to 2,304. These are the two places of the comparison "slow offset against fast offset" of
  the AMD work, now for the arrays of the AMX code and at the distances of the nightly build. 6 pairs per cell: N
  against N2.
- **Order inside a round** of the queue aq2: DY, DB, E0, N, N2, or the reverse. So each of the four comparisons
  uses two neighbours.
- **Four position runs at the end of the queue aq2**, after the last timing run and after the reference run.
  (Changed at 20:49 UTC: they run first, as the queue aq2p. See the next subsection.) Each
  runs the server under the sampler spsample, with AMX on: nightly build y with 4 users and with 16 users (prompt
  2048, the cells of the test), probe build Y with 4 and with 16 users. They give no time value. They answer three
  open points: whether the nightly places hold with prompt 2048 and with 16 users, where build Y has its arrays
  (now read from compiled code, P est.), and whether Q of build Y differs from worker to worker.
- **Limit of the settings N and N2.** Build YB gives all workers one Q place, and the nightly build gives each
  worker its own. The objects that no switch moves stand at other distances to the arrays than in the nightly
  build. So N is the nightly placement for T, S, P and O only.
- **Run counts.** Queue aq2: 24 runs of part C, 60 runs of the parts D to G (5 settings, 6 rounds, 2 cells), 1
  reference run, 4 position runs: 89 runs. (Changed at 20:49 UTC: queue aq2p 4 runs, queue aq2 87 runs.) Pass numbers: N 89100 + k (4 users) and 89300 + k (16 users), N2 89200
  + k and 89400 + k, position runs 80921 to 80924.

**Predictions for the parts F and G and for the position runs (mine, 2026-12-04 19:12 UTC; I had seen an interim
read-out of 8 runs of the queue aq, none of them at these settings):**
- Part F gives "same" for the layer time in both cells. Part G gives "same" for the layer time in both cells.
- The decode rate may be "open" in some comparisons, as before.
- Position runs of the nightly build y: T 3,008, S 512, P 1,792, O 512 in every sampled worker, with 4 and with
  16 users. Q at many offsets.
- Position runs of build Y: T 3,968, S 0, O 0, P 1,472 in every sampled worker. Q at many offsets.

### Changes after the review of the tools of the queue aq2 (2026-12-04 20:49 UTC, during the queue aq, before the first run of the queues aq2p and aq2)

Four reviewer agents read the tools of the second queue while the queue aq ran. One read the register rules of
`amx-places.py`, one the run list and the hook scripts, one the read-out `aq-readout.py`, and one the conclusions
that the plan allows. One more agent per finding tried to refute it. They reported 28 findings: 2 major, 15 minor
and 11 notes. None blocks the runs. Record: `aq2-tools-review.md`. At 20:49 UTC 18 of the 28 checks had ended, and
each of the 18 confirmed its finding. (Corrected at 21:18 UTC: see "Changes after the last verdicts of the tool review".)

**What changes in the plan.**

- **Three reference runs in the queue aq2** (before: one, at the end). Pass 80914 runs before round 1, 80915 after
  round 3, and 80916 after round 6. Reason: one run gives no span, and the rule "noisy" as written did not cover the
  queue aq2 (major finding of the review).
- **The position runs run first, as a queue of their own (queue aq2p, 4 runs).** Before, they stood at the end of
  the queue aq2. Reason: the settings N and N2 carry the label "the places of the nightly build", and setting DB
  carries the label "the offsets of the probe build". Both labels rest on places that the position runs measure in
  the cells of the test. A wrong place must show before the timing runs, not after them.
- **Run counts.** Queue aq2p: 4 runs (passes 80921 to 80924). Queue aq2: 87 runs (24 of part C, 60 of the parts D
  to G, 3 reference runs).

**What changes in the rules.** The limits (1.17 % and 0.85 %), the interval and the three words do not change.

- **Noisy.** Parts A and B: the three reference runs of the queue aq, as before. Parts C to G: the three reference
  runs of the queue aq2. A verdict of the parts C to G needs all three. A void reference run is no reference.
  The span over all six reference runs is an exploring read-out.
- **Position runs.** A position run gives a result only when three conditions hold. The run is complete. The run is
  not void (sha256 and environment as planned, AMX on). Its samples show each of the five arrays in at least one
  thread. A run that fails one of them gives no result, and its places enter no sentence of the report.
- **Places against the settings.** The read-out compares the places of T, S, P and O of each position run with
  setting N (nightly build y) or setting DB (probe build Y). When a position run with a result shows another place,
  the constants `OFFSETS_OF_NIGHTLY` or `OFFSETS_OF_Y` of `make-aq-spec.py` are corrected before the run list of the
  queue aq2 is written, and this note records the correction.
  - When the two cells show different places for one build, each cell gets the places of its own position run.
  - When the threads of one run show more than one place for an array, the setting takes the place that most
    threads show, and the report names the other places.
  - When a position run gives no result, it is repeated once. When it fails again, the settings keep their
    constants, and the report says that the label is not confirmed for that cell.
- **Part C.** The read-out compares the two placements of the run list with the two ends of the scan. When they
  differ, it prints a warning, and the pairs are not the comparison of the rule.
- **Void run, environment.** The environment of a run is compared word for word with the words that the run-list
  tool writes: the 20 words of setting B0 and the 5 switch words, in this order (one word for a run of the nightly
  build). Before, the read-out checked the 5 switch words of a run of build YB and no word of a run of build Y.

**New exploring read-outs, without a verdict word.** They answer findings of the review on what the plan can show.

- **Reach of the scan.** One run per placement finds a true difference of 1.17 % in half of the cases (major
  finding of the review). The read-out prints the size that the scan finds in 95 % of the cases: 1.17 % + t(0.95; 7)
  x sd of the 8 base runs x sqrt(1 + 1/8), with t(0.95; 7) = 1.895.
- **The two cells against each other.** The correlation of the 40 differences d of the cell with 4 users with those
  of the cell with 16 users. A placement effect that both cells share gives a positive value. The one-sided 5 %
  limit for 40 placements is 0.264. A value below the limit does not show that no effect exists.
- **Placement 0 in both queues.** The 6 runs of setting E0 (queue aq2) against the 8 base runs of the scan (queue
  aq), per cell, layer time and decode rate, in percent of the base runs. Reason: 7 of the 8 base runs of a cell
  follow a run of the other cell, and no placement run does (minor finding). The E0 runs follow a run of their own
  cell. So this read-out shows whether the base of the scan carries an effect of the run order. A drift between
  the two queues enters it too, and the reference runs bound that drift. (Corrected at 21:18 UTC: see "Changes after the last verdicts of the tool review".)
- **The nightly layout against the mean placement.** (N minus E0) minus the mean of the 40 differences d, per
  cell, layer time. Reason: part F compares the nightly layout with placement 0, which is one random placement
  (note of the review).

**What changes in the wording.**

- **Part G is "the nightly layout at two stack positions"** (score array at 512 and at 2,304). I had written that
  these are the two places of the AMD comparison "slow offset against fast offset". That overstates part G. The AMD
  run list `exec/results/amd-mech-20261130/andoria-b1a3/queue-extra-xg.spec` moved the score array alone: its two
  settings differ in `TRON_PROBE_S_OFFSET` only (I read the list on 2026-12-04). Part G moves three arrays
  together. Part A moves the score array of the AMX code alone, from 512 to 2,304. So part A is the counterpart of
  the AMD comparison for the AMX code. (Corrected at 21:18 UTC: see "Changes after the last verdicts of the tool review".)
- **A result without a difference** is written as "no effect of the size that counts was found". It is not written
  as "no effect".
- **The parts D to G share runs.** Five runs per round serve four comparisons. So their four words are not
  independent of each other.
- **Setting DY always follows a run of build YB** (12 of its 12 runs; counted on the run list). Setting DB follows
  a run of build Y in 6 of its 12 runs, and the settings E0 and N always follow a run of build YB in their own
  cell. So part D can carry an effect of the build change before the run. It is a limit of part D.

**Corrections of this note.**

- The stored table of run `H__y__p39107` holds 96 samples. The sampler was set to 160 samples, and the end of the
  run stopped it earlier. The section "Changes after the reading of the nightly places" says 160.
- The staged sampler `spsample` is the build of `exec/pr5666-intel-amd-20261201/sampler/spsample.c` (binary sha256
  `6c9feae0d18f2549`). The folder `sampler-c` beside it holds an earlier form.

**Scripts changed** (each tested at the desk; none ran in the queue aq, which uses the staged copy `scripts-03`).

- `make-aq-spec.py`: mode `positions` writes the run list of the queue aq2p, and mode `part-c` writes three
  reference runs. The run list of the queue aq is unchanged (sha256 `00917a93391dce1b`).
- `i3b35/l2-start.sh`: when the port does not answer, the script now stops the wrap program too. Before, the
  sampler and the server of a position run stayed, because the stop script ends a program named rinzler only.
- `i3b35/fq-start.sh`: before the start it checks that every wrap program of the run list and the sampler beside
  it are executable files on the test machine.
- `aq-readout.py`: the rules above, the comparison of the places, and four points of robustness. A damaged log
  line makes its run void and no longer stops the read-out. A run with the marker of a complete run and without a
  decode rate counts as not complete. The JSON file is written also when a later part stops with an error. A
  thread counts once for each array in the tables of the position runs.

**Not adopted.**

- A third nightly setting (the nightly layout with every array moved by the same amount). It would add 12 runs,
  and no finding of the queue aq asks for it yet.
- A change of the wrap script. It adds the two words PWD and SHLVL to the environment of the server of a position
  run. The record of a run shows the words that start with TRON_, GLIBC_TUNABLES or MALLOC_CONF only, so this
  difference is not checked by the read-out. A longer environment moves the stack of the main thread. The worker
  threads have stacks of their own, and two stored tables with the wrap script show one place per array. I leave
  it as a named limit of the position runs.

**What I had seen of the results of the queue aq when I fixed these changes.** The run list of the queue aq and
its rules did not change. The new read-outs and the wording were fixed after these looks:

- 18:54 UTC: an interim read-out of 8 runs.
- About 19:20 UTC: the kernel time and the decode rate of 5 placements of the cell with 16 users (a test call of
  the read-out).
- 20:10 to 20:30 UTC, from the reviewers' texts: 5 base runs of the cell with 4 users (226.94, 226.37, 225.92,
  226.91 and 226.54 us), 4 base runs of the cell with 16 users (521.07, 522.81, 522.34 and 523.45 us), and an
  interim value of part A (mean -0.035 %, sd 0.235 % and 0.254 % with 4 pairs).
- About 20:30 UTC I fixed the four exploring read-outs in the session record. This note holds them since 20:49.
- 20:48 UTC: a test call of the changed read-out on the 89 complete runs. I read these lines of it: the interim
  words of part A ("same" for both measures in both cells, 6 and 5 pairs), the interim word of the scan (no
  candidate among 25 and 29 placements), the sd of the base runs (0.186 % and 0.161 %), the reach that follows
  from them (1.60 % and 1.52 %), the correlation of the two cells over 19 placements (+0.080), and the span of two
  reference runs (0.37 %).

**Predictions for the new read-outs (mine).** I made the first three at about 20:30 UTC, before the test call of
20:48 UTC, and the last one now.

- The correlation of the two cells lies below the limit 0.264.
- The 6 runs of setting E0 lie within 0.5 % of the 8 base runs of the scan in both cells (layer time).
- The reference runs of the queue aq2 span less than 1.17 %.
- The nightly layout lies within 0.5 % of the mean placement of the scan in both cells.
- Position runs: as predicted at 19:12 UTC.

### Changes after the last verdicts of the tool review (2026-12-04 21:18 UTC, during the queue aq, before its final read-out and before the first run of the queues aq2p and aq2)

**State of the review.** All 28 checks have ended. 26 confirm their finding. 2 judge their finding not real: the
note on the tool `amx-places.py` (the tool does not check which program made a table) and the minor finding "Part
G is not the counterpart of the AMD comparison". So the sentence of 20:49 UTC "each of the 18 confirmed its
finding" held for those 18 checks, and it does not hold for all 28.

**What I had seen of the results when I fixed these changes.** Between 21:09 and 21:18 UTC I read the texts of the
last verdicts. The checking agents had read the running queue aq between 20:41 and 21:01 UTC. Their texts hold
these interim values:

- Part A with 6 of 6 pairs (the third reference run was missing, so without a word). Layer time, S at 512 minus S
  at 2,304: -0.079 % (interval -0.459 to +0.301 %) with 4 users and +0.002 % (-0.257 to +0.261 %) with 16 users.
  Kernel time: +0.138 % (+0.044 to +0.232 %) and -0.055 % (-0.117 to +0.007 %).
- The scan with 30 of 40 placements and 6 of 8 base runs per cell (20:59 UTC). With 4 users: largest |d| 0.942 %
  (at 20:41 UTC: +1.057 % at placement 34), sd of the base runs 0.325 % (the sixth base run was 228.09 us), reach
  1.88 %, 8 of 30 placements above 0.462 %, mean of d +0.116 %, interim ends of the scan at the placements 34 and
  32. With 16 users: largest |d| 0.524 % against 0.820 %, mean of d +0.098 %. Spread of the placements against
  the spread of the base runs: sd ratio 1.20 in both cells.
- An estimate of the effect of the run order from 57 runs per cell: -0.046 % with 4 users (95 % interval -0.312
  to +0.220 %) and +0.158 % with 16 users (-0.009 to +0.325 %).
- Fits of the kernel time of the scan against a desk model of address pairs: no slope above 2 standard errors.

No rule value changes: the limits 1.17 % and 0.85 %, the interval factor 1.2914 and the words stay.

**Part G: correction of my wording of 20:49 UTC.** The check of the finding on part G read the AMD records again
and judged the finding not real. I read the three result files of the fix work myself, and its reasons hold. The
AMD work compared the offsets 512 and 2,304 in two forms (fix work on andoria-11, step S3b, 4 pairs each):

- Form 1, both stack arrays of the dot-product loop moved together (first pass 2100): +4.69 us of layer time
  (interval +4.30 to +5.09 us), word "differs".
- Form 2, the score array alone (first pass 2200): +4.60 us (+3.55 to +5.65 us), word "differs". The settings A512
  and A2304 of the block XG of the root-cause work on andoria-b1a3 have this form too.
- The array of the query copies alone (first pass 2300): +0.15 us (-0.91 to +1.20 us), word "same".

Part G is form 1 for the arrays of the AMX code, at the distances of the nightly build. Part A is form 2. So my
sentence "part A is the counterpart of the AMD comparison" was too narrow, and my sentence "that overstates part
G" was wrong. Each of the two parts is the counterpart of one form. Three points stay:

- Part G moves three arrays (T, S and O). So a result of part G that is not "same" does not name the array.
- In setting N2 only S and O stand at 2,304, and T stands at 704. So the heading "the stack arrays at the slow
  place against the fast place" is wrong for T. The name of part G stays "the layout of the nightly build at two
  stack positions (score array at 512 and at 2,304)".
- No run, no run list and no rule changes.

**The scan: what it excludes, and a second pass (major finding of the review, its check, and my decision).**

- **New read-out line "what the scan alone excludes" (exploring, no verdict word).** The margin of the reach is
  t(0.95; 7) x sd of the 8 base runs x sqrt(1 + 1/8). A placement that truly differs by 1.17 % shows a |d| above
  1.17 % minus that margin in 95 % of the cases. So the scan alone excludes a difference of 1.17 % in a cell only
  when the largest |d| of the cell is at or below that value. The read-out prints the largest |d|, that value
  and the placements above it.
- **Wording.** The word of the scan keeps its name "no placement differs by the size that counts". The report
  writes it as "no single run reached the size that counts". The report says "the scan excludes a difference of
  the size that counts" only for a cell where the new line says so.
- **A second pass of the scan (queue aq3, after the queue aq2).** The check of the major finding left one decision
  to me: part C measures the two ends of the scan only, and each other placement above that value keeps one run.
  My decision: a cell gets a second pass when the final read-out of the queue aq says "does NOT exclude" for it.
  I fixed this trigger after I had seen the interim values above. At 20:59 UTC the scan did not exclude with 4
  users, and it did exclude with 16 users.
  - Runs of a cell: the 40 placements once more, in a new random order (seed text "20261204-<cell>-2"), in 8
    blocks of [5 placement runs, then 1 run of placement 0]. That is 48 runs: est. 46 minutes with 4 users and
    est. 84 minutes with 16 users. A cell runs as one group. Passes: base runs 97200 + block and placements 97300
    + placement with 4 users, 98200 + block and 98300 + placement with 16 users.
  - Three reference runs of the nightly build y (passes 80917, 80918, 80919): before the first block, after half
    of the blocks and after the last block of the queue.
  - Read-out 1, the second pass alone: the rule of part B on its own 8 base runs. d2 is the difference of a
    placement run from the mean of these base runs in percent. A placement with |d2| at or above 1.17 % is a
    candidate.
  - Read-out 2, both passes together: m = (d + d2) / 2 for each placement. s is the pooled sd of the base runs of
    both passes in percent (14 degrees of freedom). The margin of m is t(0.95; 14) x s x sqrt((1 + 1/8) / 2), with
    t(0.95; 14) = 1.761. Word of a cell: "the two passes exclude a difference of the size that counts at every
    placement" when every |m| is at or below 1.17 % minus that margin. Else the read-out names the placements
    above that value as "not excluded after two passes". No third pass follows.
  - Read-out 3 (exploring): the correlation of the 40 values d with the 40 values d2. A placement effect that
    repeats gives a positive value. The one-sided 5 % limit for 40 placements is 0.264.
  - Read-out 4 (exploring): the mean of d2 minus the mean of d. In the second pass no base run is the first run
    after a run of another cell. In the first pass 7 of 8 are. So this value holds 7/8 of the effect of the run
    order, together with the noise of the two base means.
  - Noisy and void: the rules of part B, with the three reference runs of the queue aq3.
  - Limit: m holds 7/16 of the effect of the run order of the first pass. The estimate above bounds that share to
    about 0.14 % with 4 users (7/16 of 0.312 %).
  - The tools of this pass do not exist yet. I write and test them while the queue aq2 runs. If the pass does not
    run, the report says so.
  - My prediction: with 4 users the two passes exclude a difference at every placement, and the correlation lies
    below 0.264.

**Place of the base runs in the queue (minor finding of the review and its check).**

- Two corrections of my text of 20:49 UTC under "Placement 0 in both queues". First: "follow a run of the other
  cell" must read "are the first run after a run of another cell". With 4 users, 2 of the 7 follow a run of the
  reference cell. Second: the sentence "So this read-out shows whether the base of the scan carries an effect of
  the run order" was too wide. The read-out holds 7/8 of that effect together with the drift between the two
  queues. So it shows an effect of about 0.6 to 0.7 % or more only (est. of the check).
- The mean of the 40 differences d holds 7/8 of that effect too. So does the read-out "the nightly layout against
  the mean placement".
- The read-out now counts on the run list, per cell, how many base runs and how many placement runs are the first
  run after a run of another cell, and prints both counts.
- The word of the scan can depend on that effect when a difference d lies within about 0.3 % of the line of
  1.17 %. The rule does not change. The report names this limit where it applies.
- Not adopted: a read-out "first run minus second run" over the pairs of part C as a second estimate of that
  effect. Its standard error would be est. 0.19 % with 4 users, which is wider than the interval above.

**Position runs: rules made exact (minor finding of the review and its check).**

- When the two cells show different places for one build, each cell gets the places of its own position run. The
  tools hold one set of places per build today. So in that case the run list of the queue aq2 is not written
  before `make-aq-spec.py` and `aq-readout.py` hold one set per cell and the desk cases pass again.
- When the threads of one run show more than one place for an array, the setting takes the place that most
  threads show, and the report names the other places. The read-out still prints that this array is not as in
  the setting, and the label counts as not confirmed for that cell. (This is the stricter of the two readings of
  my rule of 20:49 UTC.)
- When a position run gives no result, it is repeated once. The files of the first run are moved away between two
  queues before the repeat, because the run script skips a run that has its `.ok` marker. When it fails again,
  the settings keep their constants, and the report says that the label is not confirmed for that cell.
- A correction of `OFFSETS_OF_Y` needs no repeat of the position runs of the probe build. The read-out now takes
  the planned environment of such a run from the stored run list of the queue aq2p.
- The summary lines of the parts D to G now carry the mark "LABEL NOT CONFIRMED" for a cell whose position run
  gives no result or shows another place.

**Other changes.**

- Read-out, one defect fixed: with exactly one complete pair of part F, the read-out "the nightly layout against
  the mean placement" stopped with an error. A check found it. The queue aq2 is in that state for est. 22 of its
  est. 117 minutes.
- **Limit of the settings N and N2, more exact** (from the compiled code, by a check). The three arrays of 64
  bytes stand at the offsets 3,392, 3,648 and 3,712 in the nightly build y and at offset 0 in build YB. The
  24-byte results of the two page lookups lie in the first cache line of O in the nightly build y and outside O
  in setting N. The K plane, the V plane and `v_star` stand at offset 0 in the stored samples of the nightly
  build y (56, 41 and 11 samples). Their offsets in build YB were not read.
- Before the start of a queue: the name check of its run list is `mynames.py <run list>` (a script of the checks,
  copied to `selftest/`). The first script of the review ignored its argument. The run list of the mode `smoke`
  must not be started again: its 4 run names have markers, so no run would start and the queue would end "done".
- Not adopted: a frame check in `amx-places.py`. Its check judged it useless: it passes on a table of build YB.
  The tool gets a sentence in its head on build YB. Not adopted: a third nightly setting N3.
- The section "What part 3 does not measure" gets two bullets: a positive control, and the reads that follow a
  write to an address with the same low 12 bits.

### Correction of the environment check after the position runs (2026-12-04 22:26 UTC, after the queue aq2p, before the first run of the queue aq2)

**What the first read-out said.** The queue aq2p ran from 22:18:35 to 22:24:01 UTC (4 of 4 runs, end marker "done",
0 repeated attempts). My first read-out of 22:24:14 UTC marked both position runs of the probe build Y as void:
"environment is not the planned one (the planned words in another order or number)". The file is kept as
`delphi-3b35/aq-readout-aq2p-first.txt` (sha256 `38982c2199077b36`).

**The facts.**

- The record of each of the two runs holds the 25 planned words of its run line. Each word is there once. No word
  is missing, and no word is there in addition.
- The order of the words differs from the order of the run line.
- Cause, tested at the desk: the wrap script of a position run (`i3b35/spwrap.sh`) is a bash script that starts
  the sampler with `exec`. bash passes its environment on in its own order. A desk test on the agent machine
  (bash 5.1.16) with the 25 words of the run line gave exactly the recorded order of both runs. The same test
  without bash kept the order of the run line.
- The 123 runs of the queue aq start without the wrap script. Their order equals the run line, so the check never
  met this case before.
- The two position runs of the nightly build carry one planned word, so their order cannot differ.

**Why the order is no setting of a run.** A process reads an environment word by its name. No name appears twice
in the 25 words. The words are the same, so the size of the environment block is the same too.

**My mistake.** The rule text of 20:49 UTC says "in this order". The read-out compared the order, and the desk
case `env-order` expected a void run. That part of the rule was wrong: it made a run void for a property that
changes nothing in the run.

**The change.** The check now compares the words without their order: every planned word must be there, each the
same number of times. The desk case `env-order` now expects no void run. A new desk case `env-twice` (one planned
word twice) expects a void run.

**This change came after I had seen the result of the position runs.** It changes no limit, no time comparison and
no place. The first read-out printed the same places for the four runs as the second one.

**Effect.** 4 of 4 position runs give a result (second read-out, file `delphi-3b35/aq-readout-aq2p.txt`). The
places of T, S, P and O equal the settings N and DB in both cells. No constant of `make-aq-spec.py` is corrected.
The run list of the queue aq2 is written with the stored constants.

**A limit that stays.** The wrap script adds the two words PWD and SHLVL to the environment of the server of a
position run (named at 20:49 UTC). The record of a run lists only the words that start with TRON_,
GLIBC_TUNABLES or MALLOC_CONF.

### Rules of part 3 (fixed before the first run)

- **Part A and part C.** Difference of a pair in percent of the second run. Interval: mean plus and minus 1.2914
  times the sd of the 6 pair differences. Layer time: "same" (whole interval inside +-1.17 %), "differs" (whole
  interval outside), "open" (every other case). Decode rate: the same with +-0.85 %.
- **Part D.** Difference of a pair: DB minus DY in percent of DY. Words and limits as in part A. "same" for the
  layer time means: the patch itself costs less than the size that counts at the offsets of build Y. Part D is a
  control. It does not say where the arrays stand in a nightly build.
- **Part E.** Difference of a pair: DB minus E0 in percent of E0. Words and limits as in part A.
- **Part F** (added 19:12 UTC, before the first run of the queue aq2). Difference of a pair: N minus E0 in percent
  of E0. Words and limits as in part A.
- **Part G** (added 19:12 UTC, before the first run of the queue aq2). Difference of a pair: N minus N2 in percent
  of N2. Words and limits as in part A. N is the side with the score array at 512.
- **Position runs.** No time value of a position run enters a comparison. A position run is void when its sha256
  is not the planned one or when AMX is off. (Extended at 20:49 UTC, before the first position run: also when its
  environment is not the planned one. A run gives a result only when its samples show each of the five arrays.)
- **Part B.** Per cell: B = the mean layer time of the 8 runs of placement 0. d = 100 x (L - B) / B for the run of
  a placement. Word "no placement differs by the size that counts": every |d| is below 1.17 %. A placement at or
  above 1.17 % is a candidate, and only part C can confirm it.
- **Exploring read-outs of part B, without a limit**: the spread of the 40 values d against the spread of the 8
  runs of placement 0, the kernel time, the decode rate, and d against the base run of the same block.
- **Noisy**: the reference runs span more than 1.17 % of their mean layer time. Then no verdict is valid.
  (Made exact at 20:49 UTC, before the first run of the queue aq2: the parts A and B take the three reference
  runs of the queue aq, the parts C to G the three of the queue aq2.)
- **Void run**: its reported array addresses do not match its switches, or its environment or its sha256 is not
  the planned one. A void run makes its comparison invalid.
- A verdict needs every run of its comparison.

**Predictions for part 3 (mine, before the first run):** part A gives "same" for the layer time in both cells.
No placement of the scan reaches 1.17 %. Part C gives "same" for the layer time. For the decode rate I expect
"open" in part of the comparisons: the earlier queue found two decode rate levels, 1.1 to 1.4 % apart, that follow
the CPU of the engine thread work_queue.

**Predictions for the parts D and E (mine, 2026-12-04 18:42 UTC, before the first run of the queue aq):** part D
gives "same" for the layer time in both cells, with a mean between 0 and +0.5 % (one trial pair of the first form
gave +0.19 %). Part E gives "same" for the layer time in both cells.

### What part 3 does not measure

- Where the five arrays stand in every product build. One earlier run of the nightly build y was read (4 users,
  prompt 1024): see "Changes after the reading of the nightly places". Another nightly package can have another
  stack position, and with it other offsets of T, S and O.
- The K rows, the packed V data, the running output of each head and the running sums of the softmax. Build YA
  and build YB cannot move them. Three arrays of 64 bytes on the stack stay at offset 0 too.
- A Q offset that differs from worker to worker, as the allocator gives it in a nightly build (measured with 4
  users: 25 different offsets in 30 worker threads of the nightly build y). So no placement of the scan equals the
  layout of a nightly build for Q.
- The two effects of an offset apart (added 18:48 UTC, after the start of the queue aq, from a checking agent of
  the review; it changes no rule). A switch sets the distance of its array to the other arrays modulo 4,096 bytes,
  and the place of the 4,096-byte boundary inside the array, together. In the 41 placements S always has a
  boundary inside. Q, T and O stand at offset 0 in one placement each (22, 9 and 7). P has no boundary inside in 21
  placements and one in 20. Setting DB of the parts D and E is the only setting with S at offset 0.
- Counted passes without timers, llama-3.1-8b, and the cell G of the nightly test.
- More than 40 of the possible placements. Each array is seen at 40 of its 64 offsets.
- A second machine. All runs are on one Intel machine.
- **A positive control** (added 21:18 UTC, from a check of the review): a setting that must show a time
  difference, so that its run proves that the method sees one. The code shows no setting of the five switches that
  must change the time. Every switch value is a multiple of 64 bytes. So no read and no write of the five arrays
  crosses a cache line at any setting. That excludes the costly case of the Intel optimization manual, section
  15.8: a read across two cache lines can wait until an earlier write to an address with the same low 12 bits has
  reached the cache. Three facts stand in the place of a positive control:
  - Each run of test build YB reports the address of each array for each thread, and the read-out compares it
    with the switches. That proves the move of the arrays. A run of probe build Y or of the nightly build y has no
    such report.
  - The pair method found a difference of the size that counts on this machine: queue fq, 16 users, AMX off, fix
    build minus base build, layer time -1.519 % (interval -1.727 to -1.311 %, 8 pairs). It was another code path
    (AMX off) in another queue.
  - Part D does not prove that the method sees a difference. Its known cause is 59 more executed instructions for
    each page visit in test build YB (count of a check). At one clock cycle for each instruction that is est. 0.47
    to 0.58 % of the kernel time of a page visit. That is below the limit of 1.17 %.
- **The reads that follow a write to another address with the same low 12 address bits** (added 21:18 UTC, from
  a note of the review and its check; the Intel manual calls this 4K aliasing, section 15.8). No CPU counter was
  read. On this CPU the counter is `LD_BLOCKS.ADDRESS_ALIAS` (event 0x03, unit mask 0x04, name `addr_alias` in
  `icap/events-gnr.txt`). A desk model of one page visit of build YB counts such reads (files `alias_model.py` and
  `model_counts.tsv` of the review, copied to `selftest/`). Three address pairs change most over the 41
  placements: P written and S read in the conversion loop (0 to 31 reads), O written and the V plane read in the
  second kernel (0 to 128 reads, set by O modulo 512), and `v_star` written and O read in the update loop (29 to
  57 reads). Part A holds 1 against 26 reads of the first pair. Part G holds 0 against 128 reads of the second
  pair when the V plane stands at a multiple of 512 bytes (measured at offset 0 in the nightly build y only). The
  model counts addresses and assumes a window of 56 writes. No rule uses it. One run of setting N and one run of
  setting N2 under the counter would show whether the two settings differ in this count.

### Results of part 3, queue aq (ran 2026-12-04 18:46:57 to 21:31:47 UTC, read 21:35:05 UTC)

jhan's question behind this part: "You meant you did moving it during the A/B tests, but did not move it in
product code through git push/merge, correct?" The answer was no: the first test had not moved the arrays of the
AMX code. This queue moves them.

**State of the queue.**

- 123 of 123 runs are complete. No failed attempt was repeated. No chain ended without "ok".
- Reference runs (nightly build y in cell H, passes 80911 to 80913): layer time 225.69, 224.85 and 224.45 us. Their
  span is 0.55 % of the mean. The limit of the rule "noisy" is 1.17 %. So the queue is not noisy.
- No run is void. In each of the 120 runs of test build YB the environment, the sha256 and the reported addresses
  of the five arrays are as planned. 53 threads reported each array in each run.
- The AMX code worked on 96.28 % of the key tokens with 4 users and on 96.31 % with 16 users.
- Load of the machine, sampled before each run: 21.2 to 21.5 % of all CPUs busy, 42.4 to 42.7 % on socket 0
  (servers of another account) and 0.0 to 0.3 % on socket 1.
- jhan changed the kernel setting `kernel.perf_event_paranoid` from 4 to 1 while this queue ran (README row of
  20:33 UTC). The setting opens the CPU counters to users. No program read a counter during the queue.
- Files: `delphi-3b35/aq-readout-aq.txt` (sha256 `116da71c17eb2046`) and `delphi-3b35/aq-readout.json`
  (`ecfd4a971288d3b8`).

**Part A: the score array of the AMX code (S) at offset 512 against offset 2,304.** 6 pairs in each cell. The
difference is S at 512 minus S at 2,304, in percent of the second.

| Users | Quantity | S at 512 | S at 2,304 | Difference (interval) | Word of the rule |
|---|---|---|---|---|---|
| 4 | layer time | 226.07 us | 226.25 us | -0.079 % (-0.459 to +0.301 %) | same |
| 4 | decode rate | 79.486 tokens/s | 79.441 tokens/s | +0.058 % (-0.665 to +0.780 %) | same |
| 4 | kernel time for each key token | 158.99 ticks | 158.78 ticks | +0.138 % (+0.044 to +0.232 %) | no rule |
| 16 | layer time | 522.40 us | 522.39 us | +0.002 % (-0.257 to +0.261 %) | same |
| 16 | decode rate | 34.807 tokens/s | 34.810 tokens/s | -0.008 % (-0.214 to +0.198 %) | same |
| 16 | kernel time for each key token | 197.86 ticks | 197.97 ticks | -0.055 % (-0.117 to +0.007 %) | no rule |

- My prediction (no difference of the size that counts in the layer time, both cells) held.
- The kernel time with 4 users is 0.138 % higher with S at 512, and its interval excludes 0. With 16 users the
  sign is the other one, and the interval includes 0. The kernel time has no rule. 0.138 % is 0.22 ticks of 159
  for each key token.

**Part B: the scan.** 40 placements, one run each, against 8 runs of placement 0. d is the layer time of a
placement run minus the mean of the 8 base runs, in percent of that mean.

| Users | Mean of the base runs | sd of the base runs (span) | Lowest d | Highest d | sd of the 40 values d | Mean of d |
|---|---|---|---|---|---|---|
| 4 | 226.71 us | 0.316 % (0.977 %) | -0.560 % (placement 32) | +0.978 % (placement 34) | 0.354 % | -0.001 % |
| 16 | 522.15 us | 0.153 % (0.455 %) | -0.300 % (placement 20) | +0.540 % (placement 1) | 0.192 % | +0.103 % |

- Word of the scan in both cells: no placement differs by the size that counts. In the words of the report: no
  single run reached 1.17 %. My prediction held.
- Spread of the placements against the spread of the base runs: sd ratio 1.12 with 4 users and 1.26 with 16
  users (variance ratios 1.25 and 1.58 with 39 and 7 degrees of freedom).
- Reach of the scan (exploring): one run for each placement finds a true difference of 1.80 % with 4 users and of
  1.48 % with 16 users in 95 % of the cases.
- What the scan alone excludes (exploring): with 16 users the largest |d| is 0.540 %, below the value 0.863 %. So
  the scan alone excludes a true difference of 1.17 % at each placement there. With 4 users the largest |d| is
  0.978 %, above the value 0.535 %. 5 placements lie above that value: 14, 29, 32, 34 and 36. So the scan alone
  does NOT exclude a true difference of 1.17 % with 4 users.
- The two cells against each other (exploring): the correlation of the 40 values d with 4 users and the 40
  values d with 16 users is +0.098. The one-sided 5 % limit is 0.264. My prediction (below 0.264) held. So the
  single runs show no pattern of the placements that both user counts share.
- Place in the queue: 7 of the 8 base runs and 0 of the 40 placement runs of each cell are the first run after a
  run of another cell.
- Kernel time and decode rate have no rule in the scan. Kernel time: -0.432 to +0.361 % with 4 users and -0.354
  to +0.104 % with 16 users. Decode rate: -1.213 to +0.784 % and -0.472 to +1.440 %.
- Desk fit without a rule (tool `selftest/scan_multi.py`): the scan values against the three counts of the desk
  model of address pairs. No slope lies above zero by 2 standard errors. Two slopes lie below zero by 2 standard
  errors, both for the pair "O written, V plane read" with 16 users: kernel time -0.133 ticks for each event (2
  standard errors: 0.110), layer time -0.00160 % for each event (2 standard errors: 0.00152). A cost of such
  reads would give a slope above zero. So the scan gives no support for that cost.

**What follows from the two lines of the option `--pick`** (`PICK T:34:32 X:1:20` and `SECOND PASS T`).

- Part C compares placement 34 with placement 32 with 4 users, and placement 1 with placement 20 with 16 users.
- The second pass of the scan (queue aq3) runs for the cell with 4 users only: 51 run lines, run list
  `i3b35/specs/aq3.spec` (sha256 `083f09106571efec`).

### Results of part 3, queue aq2p: the four position runs (ran 2026-12-04 22:18:35 to 22:24:01 UTC, read 22:26:30 UTC)

A position run is the server under the register sampler, with AMX on and prompt 2048. It shows where the five
work arrays of the AMX code stand in a build without switches. No time value of these runs enters a comparison.

**State of the queue.**

- 4 of 4 runs are complete (end marker "done", 0 repeated attempts). 4 of 4 give a result: each is complete, none
  is void, and the samples of each show all five arrays.
- The first read-out of 22:24:14 UTC marked the two runs of the probe build as void by the order of their
  environment words. That check was wrong, and I corrected it (section "Correction of the environment check after
  the position runs"). The places below are the same in both read-outs.
- Load of the machine before the queue: 21.23 % of all CPUs busy, 42.43 % on socket 0 (servers of another
  account) and 0.02 % on socket 1.
- Files: `delphi-3b35/aq-readout-aq2p.txt` (sha256 `d86a950afc705663`), the first read-out
  `delphi-3b35/aq-readout-aq2p-first.txt` (`38982c2199077b36`), sample tables `delphi-3b35/l2/sp/`.

**The places.** A cell gives the offset inside the 4,096-byte page and, in brackets, the threads that showed it.

| Build | Users | Sample rounds | Sample lines in the first and the second kernel | Threads | T | S | P | O | Q |
|---|---|---|---|---|---|---|---|---|---|
| nightly build y (sha256 `83fc3961befa17d9`) | 4 | 102 | 68 and 51 | 46 | 3,008 (36) | 512 (45) | 1,792 (46) | 512 (31) | 23 offsets in 29 threads (128 to 3,968) |
| nightly build y | 16 | 196 | 311 and 238 | 41 | 3,008 (40) | 512 (41) | 1,792 (41) | 512 (40) | 34 offsets in 40 threads (0 to 3,904) |
| probe build Y (sha256 `a0b197549f9e764e`) | 4 | 102 | 77 and 50 | 47 | 3,968 (40) | 0 (46) | 1,472 (47) | 0 (33) | 26 offsets in 35 threads (320 to 3,712) |
| probe build Y | 16 | 190 | 288 and 232 | 41 | 3,968 (40) | 0 (41) | 1,472 (41) | 0 (40) | 32 offsets in 40 threads (128 to 3,904) |

- No thread shows more than one offset for T, S, P or O. For Q, 5, 0, 6 and 2 threads show more than one offset
  (the four rows in their order).
- The thread pointer stands at offset 1,600 in every sampled thread of all four runs.
- The read-out compared T, S, P and O of each run with the setting of the queue aq2: setting N (T 3,008, S 512,
  P 1,792, O 512) for the nightly build, and setting DB (T 3,968, S 0, P 1,472, O 0) for the probe build. They
  are equal in all four runs. So no constant of `make-aq-spec.py` changes, and both cells have the same places.

**Predictions against results.**

- Places of the nightly build (T 3,008, S 512, P 1,792, O 512 in every sampled worker, with 4 and with 16 users,
  Q at many offsets): held.
- Places of the probe build (T 3,968, S 0, P 1,472, O 0, Q at many offsets): held. The value of P was an estimate
  before these runs. It is measured now.
- Sample rounds (plan: about 90 to 104 of 160 with 4 users, 187 to 200 of 200 with 16 users): 102 and 102, 196
  and 190. Held.

**What the position runs do not show.** The places of Q differ between the workers of one run, and the settings
of the queue aq2 give all workers one place of Q. This limit was named before the runs.

### Results of part 3, queue aq2: the parts C to G (ran 2026-12-04 22:27:35 UTC to 2026-12-05 00:24:19 UTC, read 00:26:41 UTC)

The queue aq2 holds the pair comparisons C to G: 87 timing runs, each with AMX on. A pair is two runs of one
round. The settings: placement 0 (the base placement of the scan), setting DB (test build YB with T, S, P and O at
the places of probe build Y), setting N (the same at the places of the nightly build y, score array S at 512) and
setting N2 (setting N with the three stack arrays T, S and O moved by 1,792 bytes, score array at 2,304).

**State of the queue.**

- 87 of 87 runs are complete, each at its first attempt (end marker "done", chain line "ok", 0 repeated attempts).
- No run is void: environment, sha256 and reported array addresses are as planned in every run.
- The three reference runs span 0.27 % of their mean layer time (limit 1.17 %). So the queue is not noisy by the
  rule.
- Reference runs of the queue aq2 (nightly build y in cell H, passes 80914, 80915, 80916): layer time 225.53,
  226.13, 225.70 us, decode rate 79.625, 79.404, 79.902 tokens/s. Span of the layer time: 0.27 % of the mean.
  Complete: yes. Noisy by the rule (span above 1.17 %): no. Void: 0.
- Span of the layer time over the reference runs of the queues aq and aq2 together (no rule): 0.74 %.
- Load before each run, share of all CPUs that are busy: 21.21 to 21.53 % (84 runs: all but the 3 reference runs).
- Load before each run, the same for socket 0 (servers of another account run there): 42.40 to 42.72 % (84 runs:
  all but the 3 reference runs).
- Load before each run, the same for socket 1 (our CPUs are there): 0.00 to 0.36 % (84 runs: all but the 3
  reference runs).
- AMX share, 4 users: 96.28 to 96.28 %.
- AMX share, 16 users: 96.31 to 96.31 %.
- Threads that reported each array in a run of test build YB: 53 (72 runs: the 12 runs of probe build Y have no
  such report).
- Files: `delphi-3b35/aq-readout-aq2.txt` (sha256 `bf9f91f677f7168d`) and `delphi-3b35/aq-readout.json`
  (`261e7cef0a2da8ea`). The tool `aq-md.py` printed the lists and the table of this section from the JSON file.

**The comparisons.** Difference = first side minus second side, in percent of the second side. The interval is the
97.5 % interval of the mean of the 6 pair differences. Words of the rule: "same" (whole interval inside the
limit), "differs" (whole interval outside), "open" (every other case). Limits: +-1.17 % for the layer time and
+-0.85 % for the decode rate. The kernel time (time inside the attention kernel for each key token) has no rule.

| Part | Users | First side | Second side | Quantity | First | Second | Difference (interval) | Word of the rule |
|---|---|---|---|---|---|---|---|---|
| C | 4 | placement 34 (slowest placement of the scan) | placement 32 (fastest placement of the scan) | layer time | 226.50 us | 226.49 us | +0.002 % (-0.571 to +0.576 %), factor 1.2914, 6 pairs | same |
| C | 4 | placement 34 (slowest placement of the scan) | placement 32 (fastest placement of the scan) | decode rate | 79.159 tokens/s | 79.385 tokens/s | -0.283 % (-0.857 to +0.290 %), factor 1.2914, 6 pairs | open |
| C | 4 | placement 34 (slowest placement of the scan) | placement 32 (fastest placement of the scan) | kernel time for each key token | 158.82 ticks | 158.60 ticks | +0.135 % (-0.011 to +0.281 %), factor 1.2914, 6 pairs | no rule |
| C | 16 | placement 1 (slowest placement of the scan) | placement 20 (fastest placement of the scan) | layer time | 522.88 us | 522.09 us | +0.150 % (-0.257 to +0.557 %), factor 1.2914, 6 pairs | same |
| C | 16 | placement 1 (slowest placement of the scan) | placement 20 (fastest placement of the scan) | decode rate | 34.809 tokens/s | 34.845 tokens/s | -0.100 % (-1.117 to +0.918 %), factor 1.2914, 6 pairs | open |
| C | 16 | placement 1 (slowest placement of the scan) | placement 20 (fastest placement of the scan) | kernel time for each key token | 197.88 ticks | 197.77 ticks | +0.055 % (-0.129 to +0.239 %), factor 1.2914, 6 pairs | no rule |
| D | 4 | test build YB at the offsets of probe build Y | probe build Y | layer time | 226.78 us | 227.31 us | -0.231 % (-0.800 to +0.338 %), factor 1.2914, 6 pairs | same |
| D | 4 | test build YB at the offsets of probe build Y | probe build Y | decode rate | 79.123 tokens/s | 79.081 tokens/s | +0.054 % (-0.526 to +0.634 %), factor 1.2914, 6 pairs | same |
| D | 4 | test build YB at the offsets of probe build Y | probe build Y | kernel time for each key token | 158.86 ticks | 158.71 ticks | +0.099 % (-0.065 to +0.262 %), factor 1.2914, 6 pairs | no rule |
| D | 16 | test build YB at the offsets of probe build Y | probe build Y | layer time | 522.66 us | 522.34 us | +0.063 % (-0.238 to +0.363 %), factor 1.2914, 6 pairs | same |
| D | 16 | test build YB at the offsets of probe build Y | probe build Y | decode rate | 34.790 tokens/s | 34.717 tokens/s | +0.211 % (-0.293 to +0.714 %), factor 1.2914, 6 pairs | same |
| D | 16 | test build YB at the offsets of probe build Y | probe build Y | kernel time for each key token | 197.96 ticks | 198.17 ticks | -0.107 % (-0.270 to +0.057 %), factor 1.2914, 6 pairs | no rule |
| E | 4 | test build YB at the offsets of probe build Y | test build YB at placement 0 | layer time | 226.78 us | 226.80 us | -0.006 % (-0.638 to +0.627 %), factor 1.2914, 6 pairs | same |
| E | 4 | test build YB at the offsets of probe build Y | test build YB at placement 0 | decode rate | 79.123 tokens/s | 79.067 tokens/s | +0.073 % (-0.500 to +0.645 %), factor 1.2914, 6 pairs | same |
| E | 4 | test build YB at the offsets of probe build Y | test build YB at placement 0 | kernel time for each key token | 158.86 ticks | 158.88 ticks | -0.007 % (-0.356 to +0.342 %), factor 1.2914, 6 pairs | no rule |
| E | 16 | test build YB at the offsets of probe build Y | test build YB at placement 0 | layer time | 522.66 us | 522.24 us | +0.081 % (-0.188 to +0.349 %), factor 1.2914, 6 pairs | same |
| E | 16 | test build YB at the offsets of probe build Y | test build YB at placement 0 | decode rate | 34.790 tokens/s | 34.901 tokens/s | -0.315 % (-1.373 to +0.742 %), factor 1.2914, 6 pairs | open |
| E | 16 | test build YB at the offsets of probe build Y | test build YB at placement 0 | kernel time for each key token | 197.96 ticks | 197.95 ticks | +0.004 % (-0.197 to +0.205 %), factor 1.2914, 6 pairs | no rule |
| F | 4 | test build YB at the places of the nightly build y | test build YB at placement 0 | layer time | 226.62 us | 226.80 us | -0.077 % (-0.437 to +0.282 %), factor 1.2914, 6 pairs | same |
| F | 4 | test build YB at the places of the nightly build y | test build YB at placement 0 | decode rate | 79.316 tokens/s | 79.067 tokens/s | +0.316 % (-0.309 to +0.942 %), factor 1.2914, 6 pairs | open |
| F | 4 | test build YB at the places of the nightly build y | test build YB at placement 0 | kernel time for each key token | 158.64 ticks | 158.88 ticks | -0.148 % (-0.408 to +0.111 %), factor 1.2914, 6 pairs | no rule |
| F | 16 | test build YB at the places of the nightly build y | test build YB at placement 0 | layer time | 522.04 us | 522.24 us | -0.040 % (-0.236 to +0.157 %), factor 1.2914, 6 pairs | same |
| F | 16 | test build YB at the places of the nightly build y | test build YB at placement 0 | decode rate | 34.859 tokens/s | 34.901 tokens/s | -0.115 % (-1.233 to +1.002 %), factor 1.2914, 6 pairs | open |
| F | 16 | test build YB at the places of the nightly build y | test build YB at placement 0 | kernel time for each key token | 197.98 ticks | 197.95 ticks | +0.014 % (-0.174 to +0.202 %), factor 1.2914, 6 pairs | no rule |
| G | 4 | nightly layout, score array at 512 | nightly layout moved by 1,792 bytes, score array at 2,304 | layer time | 226.62 us | 227.69 us | -0.467 % (-1.176 to +0.243 %), factor 1.2914, 6 pairs | open |
| G | 4 | nightly layout, score array at 512 | nightly layout moved by 1,792 bytes, score array at 2,304 | decode rate | 79.316 tokens/s | 78.983 tokens/s | +0.426 % (-0.810 to +1.663 %), factor 1.2914, 6 pairs | open |
| G | 4 | nightly layout, score array at 512 | nightly layout moved by 1,792 bytes, score array at 2,304 | kernel time for each key token | 158.64 ticks | 158.69 ticks | -0.033 % (-0.421 to +0.354 %), factor 1.2914, 6 pairs | no rule |
| G | 16 | nightly layout, score array at 512 | nightly layout moved by 1,792 bytes, score array at 2,304 | layer time | 522.04 us | 522.07 us | -0.005 % (-0.255 to +0.244 %), factor 1.2914, 6 pairs | same |
| G | 16 | nightly layout, score array at 512 | nightly layout moved by 1,792 bytes, score array at 2,304 | decode rate | 34.859 tokens/s | 34.793 tokens/s | +0.193 % (-0.306 to +0.692 %), factor 1.2914, 6 pairs | same |
| G | 16 | nightly layout, score array at 512 | nightly layout moved by 1,792 bytes, score array at 2,304 | kernel time for each key token | 197.98 ticks | 197.91 ticks | +0.037 % (-0.064 to +0.137 %), factor 1.2914, 6 pairs | no rule |

Pair differences in percent of the second side, one value for each round, and the CPU of the engine thread work_queue in each run:

- part C, 4 users, layer time: -0.518 +0.499 -0.490 +0.326 -0.128 +0.325
- part C, 4 users, decode rate: -0.069 -0.759 +0.079 -0.934 +0.053 -0.069
- part C, 4 users, CPU of the engine thread work_queue: CS [93, 88, 94, 88, 88, 87]; CF [88, 90, 88, 91, 87, 95]
- part C, 16 users, layer time: +0.002 -0.364 +0.128 +0.565 +0.313 +0.256
- part C, 16 users, decode rate: +0.279 +1.171 -0.282 -0.694 -1.073 +0.002
- part C, 16 users, CPU of the engine thread work_queue: CS [87, 90, 89, 87, 87, 92]; CF [88, 88, 94, 89, 91, 88]
- part D, 4 users, layer time: +0.133 -0.973 -0.412 +0.036 +0.181 -0.350
- part D, 4 users, decode rate: -0.171 +0.822 +0.135 -0.332 +0.239 -0.368
- part D, 4 users, CPU of the engine thread work_queue: DB [87, 88, 87, 87, 90, 87]; DY [93, 88, 87, 87, 88, 90]
- part D, 16 users, layer time: -0.353 +0.257 +0.052 +0.007 +0.295 +0.118
- part D, 16 users, decode rate: +0.025 -0.336 +0.829 +0.376 +0.100 +0.272
- part D, 16 users, CPU of the engine thread work_queue: DB [88, 87, 91, 92, 88, 87]; DY [88, 88, 94, 88, 89, 87]
- part E, 4 users, layer time: -0.827 +0.180 +0.048 -0.121 +0.683 +0.002
- part E, 4 users, decode rate: +0.732 -0.284 +0.455 -0.042 -0.436 +0.011
- part E, 4 users, CPU of the engine thread work_queue: DB [87, 88, 87, 87, 90, 87]; E0 [95, 87, 88, 89, 90, 88]
- part E, 16 users, layer time: +0.050 +0.152 -0.063 -0.235 +0.258 +0.322
- part E, 16 users, decode rate: -0.886 -0.347 +0.966 +0.355 -1.099 -0.881
- part E, 16 users, CPU of the engine thread work_queue: DB [88, 87, 91, 92, 88, 87]; E0 [90, 87, 89, 88, 90, 90]
- part F, 4 users, layer time: -0.600 +0.155 -0.009 +0.042 -0.160 +0.108
- part F, 4 users, decode rate: +0.627 -0.072 +0.249 +0.795 -0.415 +0.713
- part F, 4 users, CPU of the engine thread work_queue: N [87, 92, 93, 90, 93, 90]; E0 [95, 87, 88, 89, 90, 88]
- part F, 16 users, layer time: +0.056 -0.050 -0.244 -0.071 +0.198 -0.124
- part F, 16 users, decode rate: -0.876 +0.971 +0.676 +0.306 -0.908 -0.860
- part F, 16 users, CPU of the engine thread work_queue: N [88, 90, 90, 89, 95, 88]; E0 [90, 87, 89, 88, 90, 90]
- part G, 4 users, layer time: -0.594 -0.889 +0.373 -1.087 -0.009 -0.594
- part G, 4 users, decode rate: +0.925 +0.674 -0.745 +1.446 -0.788 +1.047
- part G, 4 users, CPU of the engine thread work_queue: N [87, 92, 93, 90, 93, 90]; N2 [87, 88, 94, 88, 91, 92]
- part G, 16 users, layer time: +0.201 -0.003 -0.199 +0.055 +0.182 -0.266
- part G, 16 users, decode rate: -0.448 +0.182 +0.732 +0.200 +0.106 +0.384
- part G, 16 users, CPU of the engine thread work_queue: N [88, 90, 90, 89, 95, 88]; N2 [88, 90, 95, 87, 88, 88]

**Lines without a rule.**

- 4 users: 6 runs at placement 0 in the queue aq2 against 8 base runs of the queue aq: layer time 226.80 us
  against 226.71 us (+0.038 %), decode rate 79.067 against 79.400 tokens/s (-0.420 %).
- 4 users: nightly layout against the mean placement of the scan: (N - E0) -0.077 % minus the mean of the 40 scan
  differences -0.001 % = -0.077 % (6 pairs).
- 16 users: 6 runs at placement 0 in the queue aq2 against 8 base runs of the queue aq: layer time 522.24 us
  against 522.15 us (+0.018 %), decode rate 34.901 against 34.788 tokens/s (+0.325 %).
- 16 users: nightly layout against the mean placement of the scan: (N - E0) -0.040 % minus the mean of the 40 scan
  differences +0.103 % = -0.142 % (6 pairs).

**What the words say.**

- Layer time: "same" in 9 of the 10 comparisons of this queue, and "open" in 1. No comparison has the word
  "differs".
- The one "open" is part G with 4 users: -0.467 % (interval -1.176 to +0.243 %). The lower end lies 0.006 points
  beyond the limit of -1.17 %.
- Decode rate: "same" in 4 of the 10 comparisons, and "open" in 6.

**Part G with 4 users in detail.** Setting N minus setting N2.

- Layer time of the 6 runs of setting N: 226.93, 226.73, 226.63, 226.87, 226.21, 226.35 us (mean 226.62 us, sd
  0.13 % of the mean).
- Layer time of the 6 runs of setting N2: 228.28, 228.77, 225.79, 229.36, 226.23, 227.70 us (mean 227.69 us, sd
  0.62 % of the mean).
- The upper end of the interval (+0.243 %) lies inside the limit. So the 6 pairs exclude that setting N is slower
  than setting N2 by the size that counts. They do not decide whether setting N2 is slower than setting N by 1.17
  % or more.
- The decode rate moves the other way in the same runs: +0.426 % (-0.810 to +1.663 %).
- The kernel time for each key token shows no difference of that size: -0.033 % (-0.421 to +0.354 %). This timer
  sums the time inside the attention kernel over all worker threads.
- A look outside the rule, made after the read-out. The queues aq and aq2 hold 96 runs of test build YB with 4
  users (mean layer time 226.68 us, sd 0.35 % of the mean). Sorted from the slowest run, the 6 runs of setting N2
  have the ranks 1, 3, 7, 12, 70, 89. So 4 of the 6 are among the 12 slowest runs. By a count of all ways to place
  6 runs among 96 (hypergeometric), the chance of 4 or more is 0.19 %. This number is not corrected for the choice
  of the setting after the data were seen: the 96 runs hold 46 settings.
- The CPU of the engine thread work_queue does not explain it: the mean layer time of the runs on each of its 9
  CPUs lies within -0.28 to +0.10 % of the mean of the 96 runs.

**Predictions against results.**

- Reference runs span less than 1.17 %: held (0.27 %).
- The runs at placement 0 lie within 0.5 % of the 8 base runs of the queue aq: held (layer time +0.038 % with 4
  users, +0.018 % with 16 users).
- The nightly layout lies within 0.5 % of the mean placement of the scan: held (-0.077 % with 4 users, -0.142 %
  with 16 users).
- Parts C, E and F give "same" for the layer time in both cells: held.
- Part D gives "same" for the layer time in both cells: held. Its mean lies between 0 and +0.5 %: held with 16
  users (+0.063 %), FAILED with 4 users (-0.231 %).
- Part G gives "same" for the layer time in both cells: held with 16 users, FAILED with 4 users ("open").
- The decode rate is "open" in part of the comparisons: held (6 of 10 in this queue).


### Repeat of part G with 4 users (queue aq4): reason and rule (written 2026-12-05 00:40 UTC, before the first run of the queue aq4)

**Reason.** Part G with 4 users is the one comparison of the queue aq2 with the word "open" for the layer time:
-0.467 % (interval -1.176 to +0.243 %, 6 pairs). The 6 pairs do not decide whether setting N2 (the nightly layout
moved by 1,792 bytes, score array at 2,304) is slower than setting N (the nightly layout, score array at 512) by
the size that counts. Of all comparisons of the queue, this one stands closest to the layout of a product build.
So I repeat it with more pairs.

**What I knew when I wrote this rule.** The 12 run values of part G with 4 users, and the look outside the rule of
the section above (4 of the 6 runs of setting N2 are among the 12 slowest of the 96 runs). So I chose the repeat
after I had seen data. For that reason its words come from new runs alone.

**The runs.** Queue aq4, run list `i3b35/specs/aq4.spec`, written by `make-g2-spec.py`: 27 run lines.

- 12 rounds in cell T (4 users). Each round has one run of setting N and one run of setting N2, one after the
  other.
- Setting N runs first in the rounds 1, 4, 5, 8, 9 and 12. Setting N2 runs first in the other six rounds.
- The run lines carry the same build (test build YB), the same environment words and the same load as the run
  lines of the settings N and N2 in the queue aq2. A desk check compared the fields of the lines.
- 3 reference runs of the nightly build y in cell H: before round 1, after round 6 and after round 12 (passes
  80926 to 80928).
- New pass numbers: 89501 to 89512 (setting N) and 89601 to 89612 (setting N2). No earlier run has them.
- Only the cell with 4 users is repeated. Part G with 16 users has the word "same".

**Rule (fixed before the first run).**

- Difference of a pair: N minus N2 in percent of N2, as in part G.
- Interval: mean plus and minus 0.7486 times the sd of the 12 pair differences. The factor is t(0.9875, 11) /
  sqrt(12).
- Layer time: "same" (whole interval inside +-1.17 %), "differs" (whole interval outside), "open" (every other
  case). Decode rate: the same with +-0.85 %.
- The words of the repeat come from the 12 new pairs alone. Part G of the queue aq2 keeps its word "open".
- Noisy: the three reference runs of the queue aq4 span more than 1.17 % of their mean layer time. Then no word is
  valid.
- Void run: as in the queue aq2 (reported array addresses, environment, sha256). A void run makes the comparison
  invalid. A word needs every run of the comparison.
- No further repeat of this comparison follows, whatever the words are.
- Read-outs without a rule: the 18 pairs of both queues together (mean, sd and the interval with the factor of 18
  pairs, 0.5794), the single runs of each side with their spread, and the kernel time.

**What each word of the layer time would say.**

- "same": with 4 users the nightly layout at the two stack positions differs by less than the size that counts.
- "differs": a place effect of the size that counts with AMX on, on the Intel CPU. The report then names it as a
  finding and names the next measurement.
- "open": 12 more pairs do not decide the point. The report gives both results and the 18 pairs together.

**Read-out.** `aq-g2.py`. It uses the functions of `aq-readout.py` for one run, the checks of a run, the reference
runs and the pairs, and it changes nothing there. Desk check at 00:37:51 UTC on 2026-12-05: with the option
`--old` the script read the 6 pairs of the queue aq2 and printed the values of part G of `aq-readout.py` (layer
time -0.467 %, interval -1.176 to +0.243 %, word "open").

**Predictions (mine, before the first run).**

- Layer time: "same", with a mean between -0.8 and 0 %.
- Decode rate: "open". In the 6 pairs the sd of the pair differences of the decode rate was 0.957 %. With 12 pairs
  that gives an interval half-width of est. 0.72 %.
- The reference runs span less than 1.17 %.
- The single runs of setting N2 spread wider than those of setting N again (queue aq2: sd 0.62 % against 0.13 % of
  the mean).


### Results of part 3, queue aq3: the second pass of the scan with 4 users (ran 2026-12-05 00:26:24 to 01:15:16 UTC, read 01:19:29 UTC)

The queue aq3 repeats the scan of the 40 placements for the cell with 4 users: each placement once more, in a new
random order, with 8 runs of placement 0 between them (one after each block of 5 placement runs) and 3 reference
runs. Reason: the final read-out of the queue aq said that the scan alone does NOT exclude a true difference of
1.17 % with 4 users. The rule of this pass stands above under "A second pass of the scan" (written 2026-12-04
21:18 UTC, before the first run of the queues aq2p, aq2 and aq3). Names: d = the difference of a placement run of
the first pass from the mean of the base runs of the first pass, in percent. d2 = the same in the second pass. m =
(d + d2) / 2.

**State of the queue.**

- 51 of 51 runs of the run list are complete. Queue complete: yes.
- Void runs of the pass: none (environment, sha256 and reported array addresses as planned in every run).
- Reference runs (nightly build y in cell H, passes 80917, 80918, 80919): layer time 226.19, 226.55, 225.81 us.
  They span 0.33 % of their mean (limit 1.17 %). So the queue is not noisy by the rule.
- Machine load in the 5 s before each run of the pass (48 runs): 21.21 to 21.41 % of all CPUs busy, 42.40 to 42.74
  % of the CPUs of socket 0 (the half of the other accounts), 0.01 to 0.30 % of the CPUs of socket 1 (our half).
- AMX share of the key tokens: 96.28 to 96.28 % of a run. Threads that reported the address of each array in a
  run: 53 to 53.
- Runs with a problem line: 0.

**Read-out 1: the second pass alone (rule of part B on its own base runs).**

- Placement 0, 8 runs: 226.59 225.64 226.30 226.12 226.50 226.44 226.26 226.82 us. Mean 226.33 us, sd 0.156 %,
  span 0.523 %.
- d2 of the 40 placements: lowest -0.382 % (placement 37), highest +1.024 % (placement 28), mean +0.174 %, sd
  0.333 %.
- Candidates (a single run with |d2| at or above 1.17 %): none. Word of the rule for the pass: "no placement
  differs by the size that counts".
- What the second pass alone excludes (exploring): the largest |d2| is 1.024 %. A placement that truly differs by
  1.17 % shows |d2| above 0.856 % in 95 % of the cases. Placements above that value: 14, 26, 28. So the second
  pass alone does NOT exclude a true difference of 1.17 %.
- Place in the queue: 0 of the 8 runs of placement 0 and 2 of the 40 placement runs are the first run after a run
  of another cell.

**Read-out 2: both passes together.**

- m of the 40 placements: lowest -0.261 % (placement 22), highest +0.828 % (placement 14).
- Pooled sd of the base runs of both passes: 0.249 % (14 degrees of freedom). Margin of m: 0.329 % (t 1.761). A
  placement that truly differs by 1.17 % shows |m| above 0.841 % in 95 % of the cases. The largest |m| is 0.828 %.
- Word of the rule: "the two passes exclude a difference of the size that counts at every placement". Placements
  not excluded after two passes: none.

**Read-outs 3 and 4 (exploring, no word).**

- Correlation of d with d2 over the 40 placements: -0.057. The one-sided 5 % limit is 0.264. A placement effect
  that repeats gives a positive value.
- Mean of d2 minus mean of d: +0.175 % (mean of d2 +0.174 %, mean of d -0.001 %). In the first pass 7 of the 8
  base runs are the first run after a run of another cell, and in the second pass 0 of 8 are. So this value holds
  the effect of that place in the queue, together with the noise of the two base means.

**Every placement, layer time in percent of the base mean of its pass.**

| Placement | Q | T | S | P | O | d (first pass) | d2 (second pass) | m |
|---|---|---|---|---|---|---|---|---|
| 1 | 1408 | 1536 | 384 | 576 | 576 | -0.522 % | +0.451 % | -0.035 % |
| 2 | 384 | 4032 | 1920 | 2752 | 1664 | -0.198 % | -0.060 % | -0.129 % |
| 3 | 2112 | 768 | 1216 | 2560 | 3328 | -0.190 % | +0.251 % | +0.031 % |
| 4 | 3392 | 2432 | 3456 | 384 | 1344 | +0.128 % | -0.360 % | -0.116 % |
| 5 | 2240 | 2176 | 3008 | 2240 | 3520 | -0.090 % | +0.239 % | +0.075 % |
| 6 | 832 | 3136 | 3392 | 1664 | 3072 | -0.083 % | +0.080 % | -0.001 % |
| 7 | 1472 | 896 | 2368 | 1536 | 0 | +0.215 % | +0.002 % | +0.108 % |
| 8 | 704 | 512 | 2624 | 2944 | 1536 | -0.035 % | +0.189 % | +0.077 % |
| 9 | 3776 | 0 | 2240 | 1408 | 1856 | -0.357 % | -0.150 % | -0.253 % |
| 10 | 2624 | 2816 | 3648 | 1728 | 768 | -0.454 % | +0.445 % | -0.005 % |
| 11 | 1344 | 3712 | 2048 | 1024 | 2496 | -0.120 % | +0.815 % | +0.348 % |
| 12 | 64 | 256 | 960 | 3712 | 640 | -0.526 % | +0.477 % | -0.025 % |
| 13 | 3648 | 192 | 64 | 1792 | 2240 | -0.134 % | +0.026 % | -0.054 % |
| 14 | 2560 | 1792 | 1088 | 3968 | 448 | +0.751 % | +0.905 % | +0.828 % |
| 15 | 256 | 960 | 896 | 3008 | 128 | +0.441 % | -0.073 % | +0.184 % |
| 16 | 2368 | 3648 | 832 | 3456 | 896 | -0.101 % | +0.132 % | +0.016 % |
| 17 | 3264 | 1920 | 1664 | 3584 | 1728 | -0.273 % | +0.049 % | -0.112 % |
| 18 | 3584 | 2624 | 3200 | 3520 | 1280 | +0.147 % | -0.001 % | +0.073 % |
| 19 | 2816 | 1088 | 3520 | 256 | 1984 | -0.056 % | +0.148 % | +0.046 % |
| 20 | 1536 | 2496 | 2304 | 1984 | 2368 | -0.046 % | -0.138 % | -0.092 % |
| 21 | 3072 | 1984 | 3328 | 2496 | 64 | -0.529 % | +0.098 % | -0.215 % |
| 22 | 0 | 640 | 3776 | 1280 | 2112 | -0.381 % | -0.142 % | -0.261 % |
| 23 | 1856 | 3520 | 2944 | 3328 | 320 | +0.100 % | +0.228 % | +0.164 % |
| 24 | 2048 | 3072 | 2752 | 3200 | 2688 | +0.038 % | +0.211 % | +0.124 % |
| 25 | 3520 | 1408 | 640 | 0 | 192 | +0.030 % | +0.290 % | +0.160 % |
| 26 | 1600 | 704 | 704 | 2688 | 3200 | +0.004 % | +0.897 % | +0.451 % |
| 27 | 768 | 2048 | 192 | 2880 | 3712 | -0.067 % | +0.187 % | +0.060 % |
| 28 | 2688 | 1344 | 2688 | 4032 | 1216 | -0.034 % | +1.024 % | +0.495 % |
| 29 | 1152 | 3840 | 448 | 1216 | 3136 | +0.673 % | +0.084 % | +0.378 % |
| 30 | 1088 | 3392 | 3712 | 896 | 1024 | +0.102 % | +0.247 % | +0.175 % |
| 31 | 640 | 448 | 1536 | 640 | 3584 | -0.030 % | +0.112 % | +0.041 % |
| 32 | 1984 | 128 | 1344 | 3264 | 1792 | -0.560 % | +0.135 % | -0.212 % |
| 33 | 128 | 384 | 3904 | 64 | 1920 | +0.354 % | -0.225 % | +0.065 % |
| 34 | 2496 | 2240 | 576 | 3392 | 1472 | +0.978 % | -0.056 % | +0.461 % |
| 35 | 4032 | 3200 | 3136 | 3648 | 2944 | -0.174 % | -0.052 % | -0.113 % |
| 36 | 3968 | 2304 | 1600 | 3840 | 960 | +0.713 % | +0.078 % | +0.395 % |
| 37 | 3200 | 1280 | 1280 | 960 | 4032 | -0.030 % | -0.382 % | -0.206 % |
| 38 | 2304 | 1216 | 2112 | 1088 | 2880 | +0.117 % | +0.745 % | +0.431 % |
| 39 | 512 | 1856 | 2816 | 704 | 3648 | +0.269 % | -0.156 % | +0.056 % |
| 40 | 1920 | 3328 | 1984 | 2048 | 3264 | -0.105 % | +0.206 % | +0.050 % |

**What the words say.**

- With 4 users the two passes together exclude a difference of the size that counts (1.17 % of the layer time) at
  each of the 40 placements of the scan, with 95 % for each placement. The first pass alone did not exclude it.
- The word holds by a small amount for placement 14: its m is +0.828 %, which is 0.013 percentage points below the
  value 0.841 %. Its two runs gave d = +0.751 % and d2 = +0.905 %. The second-highest m is +0.495 %. The section
  "Confirmation runs of placement 14" below tests this placement with pairs.
- The statement holds for the 40 placements of the scan. The offsets of an array are multiples of 64 bytes, so the
  scan covers 40 of very many combinations of five offsets. It is a sample, and it does not prove that no
  placement of the five arrays has an effect.
- The scan measures the layer time. It has no rule for the decode rate and the kernel time.

**My prediction against the result.**

- Prediction (2026-12-04 21:18 UTC): with 4 users the two passes exclude a difference at every placement, and the
  correlation lies below 0.264. Result: the two passes exclude it at every placement, and the correlation is
  -0.057 (limit 0.264 for 40 placements). The prediction held.


### Confirmation runs of placement 14 (queues aq5 and aq6): reason and rule (written 2026-12-05 01:25 UTC, before the first run of the queue aq5)

**Reason.** The final read-out of the queue aq3 (read 2026-12-05 01:19:29 UTC, file
`delphi-3b35/aq-readout-final.txt`) gives the two passes of the scan with 4 users the word "the two passes exclude
a difference of the size that counts at every placement". For placement 14 the word holds by a small amount:

- Placement 14 (Q 2,560, T 1,792, S 1,088, P 3,968, O 448) is high in both passes: d = +0.751 % (run 228.42 us
  against the base mean 226.71 us) and d2 = +0.905 % (run 228.38 us against the base mean 226.33 us). Its mean m is
  +0.828 %.
- The rule excludes a true difference of 1.17 % at or below m = 0.841 %. So placement 14 lies 0.013 percentage
  points below that value. Its upper bound (m plus the margin 0.329 %) is 1.157 %.
- The second-highest mean is +0.495 % (placement 28), with the upper bound 0.824 %.
- With 16 users the single run of placement 14 gave +0.314 % (rank 5 of 40 from the top, one pass).

Two single runs do not say whether placement 14 is slower than placement 0 by a small real amount, or whether two
high runs met by chance. In the two passes 3 of 40 and 5 of 40 single runs lie at or above +0.7 %. So I test this one
placement with pairs.

**What I knew when I wrote this rule.** Every value of the final read-out of the queues aq, aq2p, aq2 and aq3. Of the
queue aq4 (it runs now) I knew the names of the finished run files, and no value. I chose placement 14 after I had
seen the data of both passes. For that reason the words of this test come from new runs alone.

**The runs.** Run lists written by `make-p14-spec.py`. Each list has 27 run lines.

- Stage 1, queue aq5 (`i3b35/specs/aq5.spec`): 12 rounds in cell T (4 users). Each round has one run of test build
  YB at placement 14 and one run at placement 0, one after the other. Placement 14 runs first in the rounds 1, 4, 5,
  8, 9 and 12. Placement 0 runs first in the other six rounds.
- 3 reference runs of the nightly build y in cell H: before round 1, after round 6 and after round 12 (passes 80929
  to 80931).
- New pass numbers: 89701 to 89712 (placement 14) and 89801 to 89812 (placement 0). No earlier run has them.
- Desk check of the run list (2026-12-05 01:23:46 UTC): the environment text of the 12 lines of placement 14 equals
  the text of the scan run of placement 14 in the queue aq3 (pass 97314). The text of the 12 lines of placement 0
  equals the text of the base runs of the queue aq3. Every pass number occurs once.
- Stage 2, queue aq6 (`i3b35/specs/aq6.spec`): the same 27 run lines for cell X (16 users), passes 88701 to 88712
  (placement 14), 88801 to 88812 (placement 0) and the reference passes 80932 to 80934. Stage 2 runs only when the
  rule below asks for it.

**Rule (fixed before the first run).**

- Difference of a pair: placement 14 minus placement 0, in percent of placement 0.
- Interval: mean plus and minus 0.7486 times the sd of the 12 pair differences. The factor is t(0.9875, 11) /
  sqrt(12).
- Layer time: "same" (whole interval inside +-1.17 %), "differs" (whole interval outside), "open" (every other
  case). Decode rate: the same with +-0.85 %.
- Second word, for the layer time alone. It answers whether placement 14 is slower than placement 0 at all:
  "a small difference is confirmed" when the first word is "same" or "open" and the whole interval lies above 0.
  "not confirmed" when the interval holds 0 or lies below 0. With the first word "differs" there is no second word.
- The words come from the 12 new pairs alone. The word of the two passes of the scan stays as it is.
- Noisy: the three reference runs of the queue span more than 1.17 % of their mean layer time. Then no word is
  valid.
- Void run: as in the queue aq2 (reported array addresses, environment, sha256). A void run makes the comparison
  invalid. A word needs every run of the comparison.
- No repeat of stage 1 follows, whatever the words are.
- Stage 2 runs when stage 1 gives "differs" or "a small difference is confirmed". It does not run in every other
  case, a queue without a valid word included. Stage 2 uses the same rule. It has no repeat.
- Read-outs without a rule: the single runs of each side with their spread, the kernel time, the CPU of the engine
  thread work_queue in each run, and the two scan values of placement 14 beside the mean of the pairs.

**What each result of stage 1 would say.**

- "same" and "not confirmed": the two high scan runs of placement 14 do not repeat in 12 pairs. No placement of the
  scan then stands near the limit.
- "same" and "a small difference is confirmed": with AMX on, the layer time on the Intel CPU depends on the
  placement of the five arrays by a small amount, below the size that counts. The five arrays move together, so the
  test does not name the array.
- "open": the test does not decide whether placement 14 differs by the size that counts. The report gives the
  interval.
- "differs": a place effect of the size that counts with AMX on, on the Intel CPU. The report then names it as a
  finding and names the next measurement.

**Read-out.** `aq-p14.py`. It uses the functions of `aq-readout.py` for one run, the checks of a run, the reference
runs and the pairs, and it changes nothing there.

**Predictions (mine, before the first run of the queue aq5).**

- Layer time: "same", with a mean between +0.3 and +0.9 %.
- Second word: "a small difference is confirmed". So stage 2 runs.
- Decode rate: "open".
- The reference runs span less than 1.17 %.

My reason for the second prediction: three runs of placement 14 lie on the high side (two with 4 users, one with 16
users). I rate a chance result as possible and less likely. That rating is a judgment, not a computed value.

**Seen after the rule was written (note of 2026-12-05 01:37 UTC).** The desk test of the read-out (01:26 UTC) used
a stand-in folder that links the two scan runs of placement 14 and 12 finished runs of placement 0. So before the
queue aq5 ran I saw the decode rates of the two scan runs of placement 14 (78.787 and 78.874 tokens/s, against
79.058 to 79.813 tokens/s in the 12 runs of placement 0) and their kernel times (159.18 and 159.51 ticks for each
key token, against 158.60 to 159.37 ticks). I had not seen them when I wrote the rule and the predictions. Both
are unchanged.


### Results of the repeat of part G with 4 users, queue aq4 (ran 2026-12-05 01:19:08 to 01:45:21 UTC, read 01:45:40 UTC)

The queue aq4 repeats part G with 4 users: 12 new pairs of setting N (test build YB at the places of the nightly
build y, score array S at 512) against setting N2 (the same with the three stack arrays T, S and O moved by 1,792
bytes, score array at 2,304), and 3 reference runs. Reason and rule: the section above, written 2026-12-05 00:40
UTC, before the first run of this queue. Difference of a pair: N minus N2 in percent of N2.

**State of the queue.**

- 27 of 27 runs of the run list are complete. Queue complete: yes.
- Void runs: none (environment, sha256 and reported array addresses as planned in every run).
- Reference runs (nightly build y in cell H, passes 80926, 80927, 80928): layer time 224.33, 225.93, 225.74 us.
  They span 0.71 % of their mean (limit 1.17 %). So the queue is not noisy by the rule.
- Machine load in the 5 s before each run of a pair (24 runs): 21.21 to 21.38 % of all CPUs busy, 42.41 to 42.67 %
  of the CPUs of socket 0 (the half of the other accounts), 0.01 to 0.28 % of the CPUs of socket 1 (our half).
- AMX share of the key tokens: 96.28 to 96.28 % of a run. Threads that reported the address of each array in a
  run: 53 to 53. Runs with a problem line: 0.

**The 12 new pairs, by the rule.**

| Quantity | Setting N (S at 512) | Setting N2 (S at 2,304) | Difference (interval) | Pairs | Word of the rule |
|---|---|---|---|---|---|
| layer time | 226.79 us | 226.96 us | -0.071 % (-0.530 to +0.389 %), factor 0.7486 | 12 | same |
| decode rate | 79.185 tokens/s | 79.076 tokens/s | +0.141 % (-0.339 to +0.621 %), factor 0.7486 | 12 | same |
| kernel time for each key token | 158.66 ticks | 158.59 ticks | +0.046 % (-0.150 to +0.242 %), factor 0.7486 | 12 | no rule |

- Pair differences of the layer time, in the order of the rounds: +0.323 +0.729 +0.088 -0.256 -1.059 +0.463 -0.822
  +0.458 -0.310 -1.005 +0.363 +0.180. sd 0.614 %.
- Pair differences of the decode rate, in the order of the rounds: -0.687 -0.452 -0.248 +0.425 +0.894 +0.067
  +1.372 -0.306 +0.012 +0.987 -0.286 -0.090. sd 0.641 %.
- Setting N ran first in the rounds 1, 4, 5, 8, 9, 12, and setting N2 first in the other rounds.
- CPU of the engine thread work_queue: setting N 88 95 88 90 88 94 90 87 87 88 87 87. Setting N2 88 88 87 90 87 88
  89 95 88 87 87 88.

**Read-outs without a rule.**

- Single runs of setting N, layer time: 226.37 227.20 225.95 225.34 226.31 227.09 227.00 227.41 227.74 226.47
  227.68 226.94 us. Mean 226.79 us, sd 0.318 % of the mean, span 1.056 %.
- Single runs of setting N2, layer time: 225.64 225.55 225.75 225.92 228.74 226.04 228.89 226.37 228.45 228.77
  226.85 226.54 us. Mean 226.96 us, sd 0.594 % of the mean, span 1.469 %.
- All 18 pairs of the queues aq2 and aq4 together (no rule and no word: the repeat was decided after the 6 pairs
  were read): layer time -0.203 % (-0.555 to +0.150 %), sd 0.608 %, factor 0.5794. Decode rate +0.236 % (-0.196 to
  +0.668 %). Kernel time +0.020 % (-0.136 to +0.175 %).
- The 6 pairs of the queue aq2, read again with the same code: layer time -0.467 % (-1.176 to +0.243 %), word
  "open". That word stays.

**What the words say.**

- Layer time: "same". With 4 users the layout of the nightly build at the two stack positions differs by less than
  the size that counts (1.17 %) in the 12 new pairs. The 6 pairs of the queue aq2 keep their word "open".
- Decode rate: "same".
- Limits. One machine and one CPU type. Only the cell with 4 users was repeated. Setting N2 moves three arrays
  together, so a difference would not name the array. The repeat was chosen after the first 6 pairs were seen, and
  for that reason its words rest on the new pairs alone.

**My predictions (written before the first run) against the results.**

- Layer time "same" with a mean between -0.8 and 0 %: the word is "same" and the mean is -0.071 %. Held.
- Decode rate "open" (est. half-width 0.72 %): the word is "same", and the half-width of the interval is 0.480 %.
  FAILED.
- The reference runs span less than 1.17 %: 0.71 %. Held.
- The single runs of setting N2 spread wider than those of setting N: sd 0.594 % against 0.318 % of the mean.
  Held.


### Count of slow starts (queues aq5 and aq7): what was seen, reason and rule (written 2026-12-05 01:54 UTC, while the queue aq5 ran; no run of the queue aq5 had been read, and the queue aq7 had not started)

**What was seen (read-outs without a rule, after the read-out of the queue aq4).**

- In the single runs of the repeat (queue aq4) the layer time of setting N2 has two groups. 8 of its 12 runs lie
  at 225.55 to 226.85 us, and 4 lie at 228.45 to 228.89 us. Setting N has all 12 runs at 225.34 to 227.74 us.
- The 6 pairs of the queue aq2 show the same. Setting N2 has 3 runs at 228.28 to 229.36 us and 3 runs at 225.79 to
  227.70 us. Setting N has all 6 runs at 226.21 to 226.93 us.
- Over both queues the 7 slow runs of setting N2 have a mean layer time of 228.75 us, and its 11 other runs have
  226.22 us. The difference is 1.12 %. The decode rate of the 7 slow runs is 1.04 % lower (78.540 against 79.366
  tokens/s for each user).
- The slow runs do not show in the time inside the attention kernel: 158.68 ticks for each key token as a mean of
  the 7 slow runs against 158.59 ticks in the 11 others. The busy ticks of the workers for each key token (386 to
  399 ticks in 4 slow and 4 other runs of the queue aq4) do not separate the two groups.
- The layer time is the period from the attention job of one layer to the job of the next layer on worker 0 (timer
  T4 of tron). The attention jobs take about one fifth of it (est. from the busy ticks, 127,000 of 609,000 ticks
  for each worker). So the extra 8,000 ticks (3 us) of a slow run are not time of the attention jobs.
- All 176 stored runs with 4 users of the queues aq, aq2, aq3 and aq4 (168 runs of test build YB at 46 settings, 7
  runs of probe build Y and 1 run of the nightly build y): 17 runs lie more than 0.7 % above the median (226.57
  us). These are 7 of the 18 runs of setting
  N2, and 10 of the 158 other runs: 1 of 22 at placement 0, 0 of 18 at setting N, 1 of 7 with probe build Y, 2 of
  2 at placement 14, and 6 more at 6 other placements of the scan.
- Not one of the 104 stored runs with 16 users lies more than 0.7 % above its median (522.44 us).
- The CPU of the engine thread work_queue at the end of a run does not separate the two groups of setting N2 (slow:
  87, 88, 87, 87, 88, 89, 88. Others: 88, 88, 87, 94, 90, 88, 91, 95, 88, 87, 92).

**The question.** A start is one start of the engine with one run of the load. Some starts with 4 users run about
1.1 % slower than the others, at every setting. Does the setting change how often a start is slow? The rules of
the means do not answer that: a setting with 4 slow starts in 10 has a mean difference of about 0.45 %, below the
size that counts (1.17 %). The numbers above raised the question, so they cannot answer it. The cause of a slow
start is not known.

**Hypothesis (not tested).** The rate of slow starts depends on the setting. It is about 4 in 10 at setting N2 and
below 1 in 10 at setting N and at placement 0.

**The two tests.**

- Queue aq5 (placement 14 against placement 0, 12 runs each): the rule below is a second rule for the same runs.
  Its first rule (mean of the pair differences) stays as written at 01:25 UTC.
- Queue aq7 (new): 20 rounds, each with one run of setting N2 and one run of setting N in the cell with 4 users,
  test build YB, AMX on, and 3 reference runs (43 run lines). Setting N2 runs first in the rounds 2, 3, 6, 7, 10,
  11, 14, 15, 18 and 19. It starts after the queue aq5, and after the queue aq6 when the rule of the confirmation
  runs asks for that queue.

**Rule of the count (fixed before the first run of the queue aq7, and before a run of the queue aq5 was read).**

- Base side: placement 0 in the queue aq5, setting N in the queue aq7. Test side: placement 14 in the queue aq5,
  setting N2 in the queue aq7.
- Limit of a queue: the median layer time of the runs of the base side of that queue, times 1.006.
- A slow start: a run of either side whose layer time lies above the limit.
- Value: the count of slow starts of each side.
- Test: Fisher's exact test with one side (more slow starts at the test side) on the two counts.
- Words: "more slow starts at the test side" when the test gives p at or below 0.05. "not shown" in every other
  case.
- A word needs a complete queue without a void run that is not noisy by its reference runs (the conditions of the
  rules of the means).
- The words come from the new runs alone. The 36 runs of the queues aq2 and aq4 and the two scan runs of placement
  14 are not counted.
- The words of the means stay. The new pairs of the queue aq7 get no word for their mean difference. That mean is
  a read-out without a rule.
- No repeat. The queues aq5, aq6 and aq7 are the last queues of this test, whatever the words are.

**The limit on the runs seen.** With this rule the queue aq2 gives 3 slow starts of 6 at setting N2 against 0 of
6 at setting N (limit 228.04 us, p = 0.091). The queue aq4 gives 4 of 12 against 0 of 12 (limit 228.34 us, p =
0.047). Both together: 7 of 18 against 0 of 18 (p = 0.0038). These values do not count: the limit was chosen on
these runs.

**What the test can find.** With 20 rounds the word "more slow starts at the test side" needs 5 slow starts at the
test side when the base side has none, and 6 when the base side has one. With a true rate of 0.39 at the test
side and 0.03 at the base side the test gives that word in 86 of 100 cases (computed from the binomial
distribution). With a rate of 0.33 against 0.06 it gives the word in 59 of 100 cases. With 12 rounds (queue aq5)
the word needs 4 slow starts against none, and the chance is 61 of 100 for the rates 0.39 and 0.03. With equal
rates of 0.06 on both sides the word comes in 2 of 1,000 cases.

**What each word would say.**

- "more slow starts at the test side": the setting changes how often a start with 4 users is slow, on this
  machine with AMX on. The mean loss of such a setting stays below the size that counts. The report then names
  the two settings and says that the cause of a slow start is not known.
- "not shown": the new runs do not show a higher rate. The counts of the queues aq2 and aq4 stay an observation
  that the new runs did not repeat.

**My predictions (written before the runs were read).**

- Queue aq5: placement 14 has 4 to 9 slow starts of 12, and placement 0 has 0 or 1. The word is "more slow starts
  at the test side". I rate this at about 55 in 100 (est.): the two scan runs of placement 14 were both slow, and
  one of 40 placements can show that by chance.
- Queue aq7: setting N2 has 5 to 11 slow starts of 20, and setting N has 0 to 2. The word is "more slow starts at
  the test side".
- Queue aq7: the reference runs span less than 1.17 %.
- Queue aq7, read-out without a rule: the mean of N minus N2 lies between -0.8 and 0 %.


**Seen after the rule of the count was written (note of 2026-12-05 01:59 UTC, read-outs without a rule on the 36 stored runs of the settings N and N2).**

- The split of the key tokens among the workers does not separate slow starts. The busiest worker has 149.6 to
  158.6 % of the mean in the 7 slow runs of setting N2, and 155.3 to 157.7 % in its other runs.
- Kernel time for each ready key token (a key token of a page that is complete): 151.33 ticks in the 7 slow runs
  of setting N2 against 151.40 ticks in its 11 other runs (-0.05 %).
- Kernel time for each pending key token (a key token of a page that the layer still waits for, 1.63 % of all key
  tokens): 602.12 ticks against 592.63 ticks (+1.60 %).
- Join wait while software pages are missing (tron counter join_wait_sw_missing_cycles): 31,003 ticks for each
  layer period against 27,954 ticks (+10.9 %).
- The run of setting N2 with 227.70 us lies between the two groups in the layer time. It has the high values of
  both counters (605.31 ticks and 31,006 ticks).
- Setting N: 592.00 ticks for each pending key token (589.02 to 599.81) and 27,418 ticks of that join wait (26,353
  to 29,085) in 18 runs.
- These two counters were picked after all counters of the 18 runs of setting N2 were compared. So this is a
  description of the slow starts. It is not a cause.
- Hypothesis (not tested): in a slow start the work on the pages with the newest tokens takes longer, and that
  work lies on the path that the layer waits for. The measurement that would test it: the time stamps of the
  pending jobs of one layer in a slow start and in another start.


### Results of the confirmation runs of placement 14 with 4 users, queue aq5 (ran 2026-12-05 01:46:20 to 02:12:27 UTC, read 02:12:59 UTC)

The queue aq5 holds 12 new pairs of test build YB at placement 14 (Q 2,560, T 1,792, S 1,088, P 3,968, O 448)
against placement 0 (Q 3,968, T 64, S 2,880, P 640, O 1,664) in cell T (4 users), and 3 reference runs. Reason and
rule: the section "Confirmation runs of placement 14" above, written 2026-12-05 01:25 UTC, before the first run of
the queue aq5. Difference of a pair: placement 14 minus placement 0, in percent of placement 0.

**State of the queue.**

- 27 of 27 runs of the run list are complete. Queue complete: yes.
- Void runs: none (environment, sha256 and reported array addresses as planned in every run).
- Reference runs (nightly build y in cell H, passes 80929, 80930, 80931): layer time 226.20, 226.32, 226.39 us.
  They span 0.08 % of their mean (limit 1.17 %). So the queue is not noisy by the rule.
- Machine load in the 5 s before each run of a pair (24 runs): 21.21 to 21.41 % of all CPUs busy, 42.41 to 42.72 %
  of the CPUs of socket 0 (the half of the other accounts), 0.01 to 0.30 % of the CPUs of socket 1 (our half).
- AMX share of the key tokens: 96.28 to 96.28 % of a run. Threads that reported the address of each array in a
  run: 53 to 53. Runs with a problem line: 0.

**The 12 new pairs, by the rule.**

| Quantity | Placement 14 | Placement 0 | Difference (interval) | Pairs | First word of the rule |
|---|---|---|---|---|---|
| layer time | 226.60 us | 226.33 us | +0.121 % (-0.113 to +0.356 %), factor 0.7486 | 12 | same |
| decode rate | 79.183 tokens/s | 79.203 tokens/s | -0.024 % (-0.357 to +0.309 %), factor 0.7486 | 12 | same |
| kernel time for each key token | 158.81 ticks | 158.75 ticks | +0.037 % (-0.129 to +0.202 %), factor 0.7486 | 12 | no rule |

- Second word of the rule for the layer time: "not confirmed".
- Stage 2 (queue aq6, the same pairs with 16 users): by the rule it does NOT run.
- Pair differences of the layer time, in the order of the rounds: +0.449 -0.084 +0.592 -0.024 +0.339 +0.227 -0.420
  -0.314 +0.427 -0.028 +0.270 +0.023. sd 0.313 %.
- Pair differences of the decode rate, in the order of the rounds: -0.423 -0.017 -0.866 +0.641 -0.275 -0.191
  +0.729 +0.303 -0.173 -0.017 -0.201 +0.200. sd 0.445 %.
- Placement 14 ran first in the rounds 1, 4, 5, 8, 9, 12, and placement 0 first in the other rounds.
- CPU of the engine thread work_queue: placement 14 87 88 87 90 88 94 88 89 88 95 87 88. Placement 0 87 87 87 95
  88 93 87 87 88 93 92 88.

**Read-outs without a rule.**

- Single runs of placement 14, layer time: 227.59 225.84 227.34 225.98 226.73 226.79 226.06 226.42 226.72 226.33
  226.83 226.61 us. Mean 226.60 us, sd 0.231 % of the mean, span 0.773 %.
- Single runs of placement 0, layer time: 226.58 226.03 226.00 226.03 225.96 226.28 227.01 227.13 225.76 226.39
  226.22 226.56 us. Mean 226.33 us, sd 0.187 % of the mean, span 0.605 %.

**What the words say.**

- Layer time: "same", second word "not confirmed". With 4 users the pairs do not confirm a difference of placement
  14 from placement 0 (the interval holds 0 and lies inside +-1.17 %). The two high scan runs of this placement
  did not repeat.
- Decode rate: "same".
- Limits. One machine and one CPU type. One placement of 40 was tested this way, and it was chosen after the data
  of the scan were seen. For that reason the words rest on the new pairs alone. The word of the two passes of the
  scan stays as it is.

**My predictions (written before the first run) against the results.**

- Layer time "same" with a mean between +0.3 and +0.9 %: the word is "same" and the mean is +0.121 %. The word
  held, and the mean lies outside the range: FAILED.
- Second word "a small difference is confirmed", so stage 2 runs: the second word is "not confirmed", and stage 2
  does not run. FAILED.
- Decode rate "open": the word is "same" (-0.024 % (-0.357 to +0.309 %)). FAILED.
- The reference runs span less than 1.17 %: 0.08 %. Held.


### Results of the count of slow starts, queue aq5 (ran 2026-12-05 01:46:20 to 02:12:27 UTC, read 02:13:05 UTC)

The count is a second rule on the runs of the queue aq5: 12 starts of placement 14 and 12 starts of placement 0 in
the cell with 4 users. Rule: the section "Count of slow starts", written 2026-12-05 01:54 UTC, before a run of
this queue was read. State, load and reference runs of the queue: the section on the results of the confirmation
runs.

**State of the queue.**

- 27 of 27 runs of the run list are complete. Queue complete: yes.
- Void runs: none (environment, sha256 and reported array addresses as planned in every run).
- Reference runs (nightly build y in cell H, passes 80929, 80930, 80931): layer time 226.20, 226.32, 226.39 us.
  They span 0.08 % of their mean (limit 1.17 %). So the queue is not noisy by the rule.
- Machine load in the 5 s before each run of a pair (24 runs): 21.21 to 21.41 % of all CPUs busy, 42.41 to 42.72 %
  of the CPUs of socket 0 (the half of the other accounts), 0.01 to 0.30 % of the CPUs of socket 1 (our half).

**The count, by the rule.**

- Median layer time of the base side (placement 0): 226.25 us. Limit (median times 1.006): 227.60 us.
- Placement 14, layer time of each start in the order of the rounds (a slow start has a star): 227.59 225.84
  227.34 225.98 226.73 226.79 226.06 226.42 226.72 226.33 226.83 226.61 us. Slow starts: 0 of 12.
- Placement 0, layer time of each start in the order of the rounds (a slow start has a star): 226.58 226.03 226.00
  226.03 225.96 226.28 227.01 227.13 225.76 226.39 226.22 226.56 us. Slow starts: 0 of 12.
- Fisher's exact test with one side: p = 1.0000 (limit 0.05). Word of the rule: "not shown".

**Read-outs without a rule.**

- Placement 14, other starts (12): mean layer time 226.60 us (225.84 to 227.59), decode rate 79.183 tokens/s,
  kernel time 158.81 ticks for each key token, CPU of the engine thread work_queue at the end of the run: 87 88 87
  90 88 94 88 89 88 95 87 88.
- Placement 0, other starts (12): mean layer time 226.33 us (225.76 to 227.13), decode rate 79.203 tokens/s,
  kernel time 158.75 ticks for each key token, CPU of the engine thread work_queue at the end of the run: 87 87 87
  95 88 93 87 87 88 93 92 88.
- Mean of the pair differences of the layer time, placement 14 minus placement 0 in percent of placement 0: +0.121
  % (interval -0.113 to +0.356 %, factor 0.7486, 12 pairs). The word of this mean: the section on the results of
  the confirmation runs.

**What the word says.**

- The 12 new pairs do not show more slow starts at placement 14 than at placement 0.
- Limits. One machine and one CPU type, 4 users only. The limit of 1.006 was chosen on the runs of the queues aq2
  and aq4. The cause of a slow start is not known. The count is a second rule on runs that have a rule of the
  mean.

**My predictions (written 01:54 UTC, before the runs were read) against the results.**

- Placement 14 has 4 to 9 slow starts of 12, and placement 0 has 0 to 1. The word is "more slow starts at the test
  side": the counts are 0 and 0, and the word is "not shown". FAILED.


**Note before the first run of the queue aq7 (written 2026-12-05 02:14 UTC, after the read-out of the queue aq5
and before the queue aq7 was started).**

- One start of placement 14 in the queue aq5 has a layer time of 227.59 us. The limit of the count is 227.60 us.
  So this start is not a slow start by the rule, by 0.01 us. If it counted, the counts would be 1 of 12 against 0
  of 12 (Fisher's exact test with one side: p = 0.5), and the word would be the same: "not shown".
- The two runs of placement 14 in the two passes of the scan were both slow starts by the limit of the stored runs
  (more than 0.7 % above the median of all stored runs with 4 users). The 12 new starts of placement 14 hold no
  slow start. So the two scan runs do not show a property of placement 14. This fits the selection of the
  placement with the highest mean out of 40.
- The rule, the limit and the run list of the queue aq7 stay as written. No number of the queue aq5 enters the
  count of the queue aq7.
- My predictions for the queue aq7 stay as written at 01:54 UTC (setting N2 has 5 to 11 slow starts of 20, setting
  N has 0 to 2, word "more slow starts at the test side"). Reason: the slow starts of setting N2 were seen in two
  queues (3 of 6 starts in the queue aq2 and 4 of 12 in the queue aq4), and the slow starts of placement 14 in two
  single runs only. I rate the prediction lower than before, at about 60 in 100 (est.), for this reason: my
  prediction of the same kind for placement 14 failed.

### Results of the count of slow starts, queue aq7 (ran 2026-12-05 02:14:36 to 02:56:15 UTC, read 02:57:07 UTC)

The queue aq7 has 20 rounds, each with one start of setting N2 and one start of setting N in the cell with 4 users
(test build YB, AMX on), and 3 reference runs. Rule: the section "Count of slow starts", written 2026-12-05 01:54
UTC, before the first run of this queue.

**State of the queue.**

- 43 of 43 runs of the run list are complete. Queue complete: yes.
- Void runs: none (environment, sha256 and reported array addresses as planned in every run).
- Reference runs (nightly build y in cell H, passes 80935, 80936, 80937): layer time 224.95, 226.23, 226.31 us.
  They span 0.60 % of their mean (limit 1.17 %). So the queue is not noisy by the rule.
- Machine load in the 5 s before each run of a pair (40 runs): 21.21 to 21.51 % of all CPUs busy, 42.41 to 42.77 %
  of the CPUs of socket 0 (the half of the other accounts), 0.00 to 0.39 % of the CPUs of socket 1 (our half).

**The count, by the rule.**

- Median layer time of the base side (setting N): 226.67 us. Limit (median times 1.006): 228.03 us.
- Setting N2, layer time of each start in the order of the rounds (a slow start has a star): 226.48 226.12 226.52
  226.34 226.49 226.18 227.01 226.79 226.65 226.90 227.28 226.28 225.99 226.27 226.65 227.26 227.01 226.72 226.77
  226.81 us. Slow starts: 0 of 20.
- Setting N, layer time of each start in the order of the rounds (a slow start has a star): 226.52 226.44 226.38
  228.56* 226.69 227.86 226.84 226.53 226.42 227.80 226.51 227.34 226.54 226.81 227.64 226.19 227.74 226.65
  228.43* 226.58 us. Slow starts: 2 of 20 (rounds 4, 19).
- Fisher's exact test with one side: p = 1.0000 (limit 0.05). Word of the rule: "not shown".

**Read-outs without a rule.**

- Setting N2, other starts (20): mean layer time 226.63 us (225.99 to 227.28), decode rate 79.222 tokens/s, kernel
  time 158.57 ticks for each key token, CPU of the engine thread work_queue at the end of the run: 88 88 87 88 92
  88 88 90 88 88 88 88 91 91 87 89 90 88 88 87.
- Setting N, slow starts (2): mean layer time 228.49 us (228.43 to 228.56), decode rate 78.712 tokens/s, kernel
  time 158.81 ticks for each key token, CPU of the engine thread work_queue at the end of the run: 87 95.
- Setting N, other starts (18): mean layer time 226.86 us (226.19 to 227.86), decode rate 79.101 tokens/s, kernel
  time 158.68 ticks for each key token, CPU of the engine thread work_queue at the end of the run: 87 87 87 88 88
  87 88 89 87 89 89 88 88 87 89 88 88 87.
- Mean of the pair differences of the layer time, setting N2 minus setting N in percent of setting N: -0.174 %
  (interval -0.375 to +0.027 %, factor 0.5441, 20 pairs). This value has no rule and no word.
- The same pairs as setting N minus setting N2 in percent of setting N2 (the direction of part G and of the
  repeat): mean +0.176 %.

**What the word says.**

- The new runs do not show more slow starts at setting N2. The counts of the queues aq2 and aq4 (7 of 18 against 0
  of 18) stay an observation that the new runs did not repeat.
- Limits. One machine and one CPU type, 4 users only. The limit of 1.006 was chosen on the runs of the queues aq2
  and aq4. The cause of a slow start is not known.

**My predictions (written 01:54 UTC, before the runs were read) against the results.**

- Setting N2 has 5 to 11 slow starts of 20, and setting N has 0 to 2. The word is "more slow starts at the test
  side": the counts are 0 and 2, and the word is "not shown". FAILED.
- The reference runs span less than 1.17 %: 0.60 %. Held.
- The mean of N minus N2 lies between -0.8 and 0 %: +0.176 %. FAILED.


**A look outside the rule at the single runs of the queue aq7 (written 2026-12-05 02:58 UTC, after the
read-out).**

- Sorted from the slowest, the 7 slowest of the 40 starts of the queue aq7 all stand at setting N: 228.56 228.43
  227.86 227.80 227.74 227.64 227.34 us. The highest start of setting N2 has 227.28 us.
- The chance that the 7 slowest of 40 starts all fall on one given side of 20 starts is 0.0042 (count of all ways,
  one side). This number is not corrected for the choice of the count 7 after the data were seen, nor for the
  choice of the side.
- In the queues aq2 and aq4 the slow starts stood at setting N2 (7 of 18 against 0 of 18 by the limit of the
  rule). In the queue aq7 the higher layer times stand at setting N, and only 2 of them reach the limit of the
  rule. So the three queues do not show one slower layout.
- Mean of the pair differences of the layer time, setting N minus setting N2 in percent of setting N2, queue by
  queue: -0.467 % (queue aq2, 6 pairs), -0.071 % (queue aq4, 12 pairs), +0.176 % (queue aq7, 20 pairs). All 38
  pairs together: -0.003 % (sd 0.527 %). The sign changes from queue to queue. The value over all pairs has no
  rule and no word: each later queue was chosen after the earlier one was read.
- Not explained: in each group of queues the higher layer times stand at one side only. In the queues aq2 and aq4
  that side is setting N2, and in the queue aq7 it is setting N. Chance can give that: both looks were made after
  the data were seen, and neither chance value is corrected for that. A property that differs between the queues
  and acts together with the layout can give it too. These runs do not tell the two apart. Insufficient data. The
  measurement that would test it: the same pairs again in two or more new queues, with the side of the higher
  layer times read for each queue. (Corrected 2026-12-05 03:04 UTC: the first form of this point said that a
  property of the queues takes part. That was wider than the data, because it left out chance.)
- By the rule written at 01:54 UTC no further queue follows. The cause of a slow start stays not known.

**Corrections and one closed lead (written 2026-12-05 04:28 UTC, after two check workflows on the page text).**

- Correction. The sentence "The sign changes from queue to queue" above is wrong. The mean of setting N minus
  setting N2 lies below 0 in the queues aq2 and aq4 (-0.467 % and -0.071 %), and above 0 in the queue aq7 (+0.176
  %). So the sign changes once, between the two earlier queues and the new queue. The conclusion stays: the three
  queues do not show one slower layout.
- Correction. The read-out of the mean of the queue aq7 and the row of the three queues use two directions and two
  bases. Setting N2 minus setting N in percent of setting N gives -0.174 %. Setting N minus setting N2 in percent
  of setting N2 gives +0.176 %. Both values come from the same 20 pairs. A text that gives one of them must name
  its direction and its base.
- Correction. The section "What was seen" of the count names the queues aq, aq2, aq3 and aq4 for its 176 runs with
  4 users. The list leaves out the queue aq2p (the sampled runs). The 176 runs are 60 of the queue aq, 2 of the
  queue aq2p, 42 of the queue aq2, 48 of the queue aq3 and 24 of the queue aq4 (counted from the run lists in
  `i3b35/specs`). The 104 runs with 16 users are 60, 2 and 42 runs of the queues aq, aq2p and aq2. No value
  changes.
- Correction of a reason. The point "Not explained" above reads "Chance can give that: both looks were made after
  the data were seen". The colon reads as a reason, and it is not the reason. Chance can give opposite sides in
  any case. The looks after the data are the reason why the two chance values (0.0038 and 0.0042) are not
  corrected and cannot count as tests.
- A lead that I checked at the desk and closed (no run). In the three queues with pairs of the settings N and N2
  the higher layer times stand at the side with the higher pass numbers: setting N2 in the queue aq2 (passes 89201
  to 89206 against 89101 to 89106) and in the queue aq4 (89601 to 89612 against 89501 to 89512), and setting N in
  the queue aq7 (89901 to 89920 against 88901 to 88920). The pass number is a number in the name of a run. In
  `i3b35/l2-chain.sh` it does two things. It seeds the random order of the arms of one run line, and each run line
  of these queues has one arm, so that order has no effect. It names the files of the run. `l2-load.py` starts
  without `--seed`, so every run sends the same prompts. The run name does not reach the command line or the
  environment of the engine. So I know no path from the pass number into a run. The queue aq5 does not follow the
  pattern: placement 0 has the higher pass numbers (89801 to 89812 against 89701 to 89712), and placement 14 has
  the higher mean layer time (+0.12 %). I take the pattern of the three queues as chance. No run tested it.

## State

| Time (UTC) | What | Detail |
|---|---|---|
| 2026-12-03 23:20 | Script copy made | `i3b35/` = the scripts of `exec/intel-amd-diff-20261202/i3b35` with the results folder and the local folder of this work. Arms B and F added to the settings file |
| 2026-12-03 23:22 | Build b done | 616 s, marker "ok". rinzler sha256 `28488d229c210fda`, runtron `b2ac8434c4bac728`. Record `exec/results/amd-mech-20261130/build/build-b.txt` |
| 2026-12-03 23:23 | Desk check of base against fix | See the table above. Equal frames, equal TLS, equal predicted offsets for Muse Glimmer |
| 2026-12-03 23:26 | Design fixed | This file, before any run |
| 2026-12-03 23:25:49 | Script copy staged on the machine | `/var/tmp/jhan/intel-amd-followup-20261203/scripts-01`, equal to the shared folder `i3b35/`, 0 syntax errors. Output `stage-scripts-01-20261203-2325.txt`. No queue and no engine of ours ran |
| 2026-12-03 23:25:49 | Load before the smoke queue (10 s sample) | Socket 0: 42.5 % busy, 61 CPUs above 50 % (three rinzler processes of the account disagg). Socket 1: 0.1 %. Our CPUs: 0.1 %. Our 4 FPGA cards not open. Free 1 GiB pages: 208 (node 0), 256 (node 1). Logged in: bhamon x1, jhan x1, jpruitt x3. File `load-snapshot-20261203-2325-before-fqsmoke.txt` |
| 2026-12-03 23:26:11 | Smoke queue `fqsmoke` started | 6 runs. Start record `queue-fqsmoke-start.txt` |
| 2026-12-03 23:32:04 | Smoke queue ended | Marker "done", 0 repeated attempts |
| 2026-12-03 23:32:14 | Smoke check | All six runs passed. The position tool stopped on the fix build (it found 0 loops) |
| 2026-12-03 23:35:42 | Positions of both builds read | `fq-positions.py` written for the fix build. Equal measured offsets: `s_pages` 3,968, `dot_q` 3,968, stack pointer 2,496 in both builds. Smoke check run again at 23:35:54, output `smoke-fq-check.txt` |
| 2026-12-03 23:36:27 | Load before the queue `fq` (10 s sample) | Socket 0: 42.5 % busy, 61 CPUs above 50 % (the same three rinzler processes of disagg, 61.58 CPUs). Socket 1: 0.1 %. Our CPUs: 0.0 %. Our 4 FPGA cards not open. Free 1 GiB pages: 208 (node 0), 240 (node 1, the other 16 pages are our huge page files of the smoke runs). Logged in: bhamon x1, jhan x1, jpruitt x3. File `load-snapshot-20261203-2336-before-fq.txt` |
| 2026-12-03 23:36:44 | Queue `fq` started detached | 115 run lines read on the machine, 0 queue and 0 engine processes of ours before the start. No taskset and no extra environment on the start command. Start record `queue-fq-start.txt`. First run `H__y__p80901` started 23:36:48. From here no command goes to the machine until the queue has ended |
| 2026-12-03 23:43:28 | Read-out tested on the first runs of the queue | 7 runs complete, 0 problem lines in the chain log. `fq-readout.py` read the reference run 1 (layer time 225.04 us, decode rate 80.163 tokens/s, AMX share 95.18 %), pair 1 of cell T with AMX on, and round 1 of the probe settings of cell T. Every check of environment, sha256 and engine log line said "yes". Output `fq-readout-interim-20261203-2343.txt` and `.json`. One pair gives no interval and no verdict word |
| 2026-12-03 23:45:24 | End time estimated again | Measured in this queue, from the start of a run to the start of the next: 56 s (cell H), 57 s (cell T, AMX on), 104 s (cell X, AMX on). Est. for the runs with AMX off: 59 s (cell T) and 114 s (cell X). Sum over the 115 runs: 9,376 s (2 h 36 min). End of the queue: about 02:13 UTC on 2026-12-04 (est.) |
| 2026-12-03 23:46:55 | Read-out tested on the first pair of cell X | 9 runs complete, 0 problem lines. Output `fq-readout-interim-20261203-2346.txt` and `.json`. Pair 1, AMX on, fix minus base: cell T layer time +0.068 %, decode rate -0.477 %. Cell X layer time +0.337 %, decode rate -1.466 %. These are single pairs. They give no interval and no verdict word. The fork session of the Intel machine ended here. The main session reads the queue after its end |
| 2026-12-04 01:53:21 | Fork session resumed twice by the main session. Desk work while the queue ran | (1) The Intel capture of item 4 is prepared: record `intel-capture.md`, scripts in `icap/` and the Intel forms in `hello/`. No command went to the machine. (2) New order from the main session (messages of 01:45 and about 01:50 UTC) for the time after the queue: read-out of the queue, read-only facts, mirror of kvhello chain 4, kvmini and the scans of `hello/list-3b35-h3.txt`, the capture when counter access is open, cleanup. (3) New desk files: `icap/h3b35.sh` (looks and detached starts on the machine), `icap/kvmini_table.py` and `icap/h4_table.py` (tables for the report), `hello/chain-3b35-cap2.sh` (counters and load samples at level 4 and level 3). The interim read-out of the queue at 01:51:01 read 106 runs without a problem line |
| 2026-12-04 02:13:26 | Queue `fq` ended | Marker "done". 115 of 115 runs at their first attempt, 0 chains that did not end with ok. The background wait on the marker ended at 02:13:36 |
| 2026-12-04 02:13:56 | Final read-out written | `fq-readout.txt` and `fq-readout.json` in the results folder. Reference runs span 0.59 % (limit 1.17 %): not noisy. Part 1 (item 1), layer time: "no loss of the yardstick size" in 4 of 4 cases. Decode rate: "no loss" in 3 cases, "open" for 16 users with AMX on (-0.513 %, interval -1.270 to +0.243 %). Part 2 (item 3), layer time: "same" in 6 of 6 contrasts. Decode rate: 2 "same", 4 "open". The numbers of every case are in the section "Results of the queue fq" above |
| 2026-12-04 02:16:22 | Read-only look and load look | `kernel.perf_event_paranoid` = 4. Caches of CPU 96: L1 data 48 KiB with 12 ways and 64 sets, L2 2,048 KiB with 16 ways, L3 442,368 KiB with 16 ways for the whole socket. Microcode 0x1000423. Socket 0 42.4 % busy (account disagg), socket 1 0.1 %, our CPUs 0.1 %. Files `look-20261204-0216-after-fq.txt`, `load-snapshot-20261204-0216-before-h4.txt` |
| 2026-12-04 02:16:35 | Mirror of kvhello chain 4 started detached (`icap/h3b35.sh h4`) | Binary `kvhello.h4` checked on the machine (sha256 `2fcfa3ff7ebd835f`), self-test passed. `FORCE_GAP=50us`, `BUDGET=450`. After it the extra list `icap/list-3b35-h4x.txt` runs (chain name h4x: level 4 with 48, 12 and 1 threads, level 3, 4 KiB pages). Start record `start-h4-20261204-0216.txt`. No command goes to the machine until the marker `hello/chain-h4x.done` exists |
| 2026-12-04 02:24:31 | Chain h4 ended (mirror of kvhello chain 4) | 475 s. Gap 50 us given by `FORCE_GAP`. 18 scans, exit 0 each, with all R lines. The scan `h4-c0-all` was skipped at the stop time (`BUDGET=450`). No kvhello huge page file left. Chain h4x (5 scans of `icap/list-3b35-h4x.txt`) ran from 02:24:31 to 02:26:34, exit 0 each. Logs `hello/chain-h4.log`, `hello/chain-h4x.log` |
| 2026-12-04 02:27:13 | kvmini and the level 3 scans started detached (`icap/h3b35.sh k3`) | Load look at 02:26:58 (`load-snapshot-20261204-0226-before-k3.txt`): socket 0 42.4 % busy, socket 1 0.1 %, our CPUs 0.0 %. The start pins `hello/kvmini-3b35-1.sh` to our side CPUs 72-74 with `taskset`, because the main thread of kvmini waits in a spin loop. The chain of the scans starts without a pin. Start record `start-k3-20261204-0226.txt` |
| 2026-12-04 02:32:27 | Chain h3 ended | kvmini ran from 02:27:13 to 02:27:33 (10 runs, all on 1 GiB pages). The 12 level 3 scans ran from 02:27:34 to 02:32:27, exit 0 each. The background wait saw the marker at 02:34:56 (lag of the shared folder). Desk read-out of the mirror started at 02:30:57 while the scans ran (no command to the machine) |
| 2026-12-04 02:33 | New step from the main session: the matched-rate test (time est. from the order of the messages) | Run kvmini4 with fewer query rows on the Intel CPU, before the capture. Desk work: script `hello/kvmini4-3b35-3.sh` (the Intel form of `kvmini4-a07-3.sh`), block `m4` in `icap/h3b35.sh`, read-out `icap/kvmini_table.py` extended to kvmini4. The builds `hello/kvmini4.h2` (sha256 `c79f211a6de37ef4`) and `hello/kvmini4.h1` (`09e8923033660d04`) made at the desk with gcc 11.4.0 and the build line of the main session. The same desk build gave the recorded sha256 of h16, h8 and h4. Smoke test of the five builds at the desk: exit 0 each |
| 2026-12-04 02:36:58 | Matched-rate test started detached (`icap/h3b35.sh m4`) | Read-only look at 02:36:44 with the frequency settings of our CPUs (`look-20261204-0236-before-m4.txt`): equal for all 48 CPUs. Load look at 02:36:45 (`load-snapshot-20261204-0236-before-m4.txt`): socket 0 42.5 % busy, socket 1 0.1 %, our CPUs 0.1 %. The start pins the script to the CPUs 72-74 with `taskset`. Start record `start-m4-20261204-0236.txt` |
| 2026-12-04 02:37:53 | Matched-rate test ended | 39 of 39 runs, 0 with a problem, 0 without 1 GiB pages. All differences lie between -0.34 and +0.13 %. Verdict by the rule of the main session: the Intel CPU shows no effect at the matched rate. Numbers in the section "Results of the kvhello and kvmini runs after the queue". A note with the mirror read-out and this result went to the main session between 02:38 and 02:42. One number of that note was wrong: it gave the correlations of the 23 scans of chain 4 as -0.50 to +0.63. The values are -0.536 to +0.628 |
| 2026-12-04 02:43:09 | Block r5 started detached (`icap/h3b35.sh r5`) | Reason: the read-out per CPU group (`icap/h4_by_cpu.py`) showed four fast worker CPUs and one slow setting on two of them. The block runs two repeats of the scan `h4-c50-all` (`icap/list-3b35-h4r.txt`, chain h4r), then the frequency look `icap/freq-look.sh` (not a timed run, pinned to the CPUs 72-74). This block was not ordered by the main session. Load look at 02:42:53 (`load-snapshot-20261204-0242-before-r5.txt`): socket 0 42.4 %, socket 1 0.1 %, our CPUs 0.1 %. Start record `start-r5-20261204-0242.txt` |
| 2026-12-04 02:44:16 | Block r5 ended | Repeats 02:43:09 to 02:44:00, exit 0 each. Frequency look 02:44:00 to 02:44:16: 44 worker CPUs at 2.70 GHz, the CPUs 108, 109, 126 and 127 at 3.99 to 4.40 GHz. Setting 3,904 on the CPUs 108 and 109: +3.17 % in repeat 1 and -0.21 % in repeat 2 (first run +2.74 %). Files `hello/freq-look.txt`, `hello/freq-load.txt`, `hello/ladder-h4-r2-c50-all-L6.txt`, `hello/ladder-h4-r3-c50-all-L6.txt` |
| 2026-12-04 02:45:53 | Capture on the Intel CPU not run | `kernel.perf_event_paranoid` = 4 at 02:16:22, 02:36:44 and 02:45:53. The capture needs 1 or lower. It waits for jhan's command `sudo sysctl -w kernel.perf_event_paranoid=1` (back with `=4` after the capture). No perf command ran. `icap/icap-stage.sh` did not run |
| 2026-12-04 02:45:54 | Cleanup and final state | Our four huge page files `slice-4-of-8` to `slice-7-of-8` removed. The list of huge page files equals `hugepages-before.txt`. Free 1 GiB pages: 208 (node 0), 256 (node 1). No process and no mount of ours. Load: socket 0 42.5 % busy (account disagg, 61.63 CPUs), socket 1 0.2 %, our CPUs 0.4 %, load average 64.80. Left on the local disk: `/var/tmp/jhan/intel-amd-followup-20261203` (7.9 MB) and the build trees `/var/tmp/jhan/l2-arm-B`, `-E`, `-F`, `-M`, `-S`. Files `look-20261204-0245-before-cleanup.txt`, `cleanup-20261204-0245.txt`, `left-20261204-0245.txt`, `load-snapshot-20261204-0245-end.txt` |
| 2026-12-04 03:27:07 | Block m5 started detached (`icap/h3b35.sh m5`): the matched-load test of the main session, script `hello/kvmini4-3b35-5.sh` | Ordered by the main session at about 03:16. Before the start: load snapshot at 03:25:58 (load average 63.06, socket 0 42.5 % busy by the account disagg, socket 1 0.1 %, our worker CPUs 0.0 %) and the new check `icap/our-cpus-check.py` at 03:26:11 and 03:27:01 (both START OK: second hardware threads of the cores 96-143 are the CPUs 240-287 on socket 1, the 96 CPUs 0.05 % busy, programs of other accounts 0.034 CPUs there, 212.2 GiB free on memory node 1). Finding of the check: each of the three rinzler processes of disagg has 24 sleeping threads that may use all 288 CPUs. Two small changes in the script before the run: one line "step times" for each step, and two steps without load (8 and 4 query rows, 12 lab threads). `kernel.perf_event_paranoid` = 4 |
| 2026-12-04 03:28:54 | Block m5 ended: the matched load was not reached | 03:27:08 to 03:28:54, 19 of 19 steps, no PROBLEM line, every lab run on 1 GiB pages. Largest load factor 1.40 (4 query rows, 12 lab threads, 72 stream threads). With 16 query rows 1.07 to 1.16. The rule asks for 1.5. By the rules of the README.md row of 03:13 the test says nothing new. For the record: the 10 pair differences under load are -0.04 to +0.24 %, the control is -0.03 %. Stream load: 12.42 to 12.49 GB/s for each thread with one thread on a core (299.8 GB/s with 24 threads, 447.2 GB/s with 36), 6.46 to 6.52 GB/s with two threads on a core (310.2 and 469.6 GB/s in all). Files `hello/kvmini4-run5.txt`, `.done`, `.table.txt`, `.json`, `.readout.txt`. Section "Matched-load test on delphi-3b35" above |
| 2026-12-04 03:29:46 | Look after block m5 | No process of ours. Free 1 GiB pages 208 (node 0) and 256 (node 1), as before. Load average 88.59 as the 1-minute value at 03:29:36 (still high from our own run with up to 84 busy threads), socket 0 42.5 % busy (disagg, 61.58 CPUs), socket 1 0.1 %, our worker CPUs 0.0 %. `kernel.perf_event_paranoid` = 4. Left on the local disk: the binaries `kvmini4.pt` and `membw.v3` and the file `m5.out` in `/var/tmp/jhan/intel-amd-followup-20261203/hello`. Files `our-cpus-check-20261204-0329-after-m5.txt` and `load-snapshot-20261204-0329-after-m5.txt` |
