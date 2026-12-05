# Fixing the decode slowdown seen on the AMD CI machine

Written 2026-11-28 18:10 UTC by the Claude session that executed the debug plan [Ref1]. Revised after review
round 1 (18:32 UTC), round 2 (18:40 UTC) and round 3 (18:42 UTC). The findings F1 to F10 are in the review file
beside this document. This document is a plan. None of its tests has run. No tron source is changed. All times
are UTC.

## Short version

On the AMD CI machine Muse Glimmer with 8 users is 1.6 % to 1.9 % slower since the nightly of 2026-11-26, and
llama-3.1-8b with 32 users was 1.2 % and 1.0 % slower for two nights and is inside its normal band on the third.
Tests on AMD test machines show that the speed of the software attention function follows the position of the
worker stack frames inside a memory page of 4,096 bytes, and tron PR 5022 changed two sizes that moved the nightly
build to a slow position for Muse Glimmer. The plan first tests the hypothesis that two work arrays of that
function are the cause, then gives them a constant place in the source and checks both models against the build of
Nov 25, and it holds a second stage for llama-3.1-8b, whose loss is not explained yet.

## Words used here

- tron: the inference program under test. rinzler: its production server. runtron: its command-line tool.
- PR: pull request, one change to the tron repository. CI: continuous integration, the automatic test runs.
- Nightly: the system test that installs the newest tron package on a CI machine every night and measures decode
  rates. Nightly machine: andoria-b1a3, the AMD CI machine (2 AMD EPYC 9654 CPUs, 8 FPGA cards). FPGA: the
  accelerator card that runs the dense part of a model.
- AMD test machine: another machine with the same CPU model, on which we may run tests. Intel test machine:
  delphi-3b35. Build machine: sw-dev-01, a general Linux server.
- Commit x: `73ab189135`, the nightly of Nov 25 (last normal night). Commit y: `d78690dbf6`, the nightly of Nov 26
  (first low night). Commit a: `1a7e0b637e`, the parent of PR 5022. Commit b: `67a380d9c0`, the merge of PR 5022.
- Nightly file x, nightly file y: the rinzler executable of the nightly package of Nov 25 and of Nov 26. A nightly
  file holds all models.
- Our build X, A, B, Y: our rinzler build of commit x, a, b, y. It holds two models only (Muse Glimmer and
  llama-3.1-8b).
- Engine: one rinzler process with its own FPGA cards. tp4, tp2: a model on 4 or 2 cards.
- Cell: one model with one load. Cell G: Muse Glimmer tp4, 2 engines, 8 users in total, prompt 1024. Cell L:
  llama-3.1-8b tp2, 4 engines, 32 users in total, prompt 4096. Cell C: llama-3.1-8b tp2, 4 engines, 8 users in
  total, prompt 1024. Cell C is the control: its nightly series did not move.
- TPS: decode tokens per second per user. TTFT: time to first token.
- Decode step: one pass of the model in which every user of an engine gets one token.
- Worker: one thread of the worker pool of an engine. Section: the attention work that one worker gets for one
  layer. A layer is done when its slowest section is done.
- Key row: the stored key vector of one token (256 bytes). Key token: a token whose key row is read. Visit: one KV
  page applied to one query token.
- Layer: one of the stacked blocks of a model. Muse Glimmer has 52 layers. The CPU computes the attention of 39 of
  them (software-attention layers). The FPGA cards compute the attention of the other 13. For llama-3.1-8b on two
  cards the CPU computes the attention of all 32 layers.
- KV page: a 64-token block of stored keys and values. Memory page: 4,096 bytes of memory, the unit of the CPU's
  address translation. This document always writes "KV page" or "memory page".
- kv_mul: query heads per KV head. It is 16 for Muse Glimmer and 4 for llama-3.1-8b.
- AMX, AVX: CPU instruction sets. The AMD CPU has AVX and no AMX. The Intel CPU of delphi-3b35 has both.
- Attention kernel: the compiled function `apply_page_range` with `apply_page_tok` inlined into it. Every model
  shape has its own copy. On the AMD CPU its AVX path runs.
- `s_pages`: the score array of one KV page (kv_mul × 64 values of 4 bytes). `dot_q`: the copy of the kv_mul query
  vectors that the dot products read. Together: the two work arrays.
- Stack: the memory area of a thread for the local data of its function calls. Stack frame: the part of the stack
  that one function call uses. Stack pointer: the CPU register with the address of the current frame. Stack slot: a
  place in a frame where the compiler keeps one value.
- TLS (thread-local storage): a block of per-thread variables. The C library (glibc) puts it at the top of every
  thread stack. So its size moves all stack frames of the thread.
- Position: the stack pointer inside the attention kernel, modulo 4096. Offset of an array: its start address,
  modulo 4096. Slow zone: the positions, or the offsets, at which the kernel is slow.
- glibc setting: the environment variable `GLIBC_TUNABLES=glibc.rtld.optional_static_tls=<bytes>` (512 by default).
  More bytes move the stack frames of all threads of the engine down by the difference. No file changes.
- Level L2: a rinzler file started by hand, with the load of the nightly test. Level L3: runtron with our builds.
- Arm: one file or build under test, with its environment. Pass: every cell runs once on every arm.
- Decision rule: section 4.7 of the debug plan [Ref1]. Look: a planned evaluation, after 4 passes and once more
  after 8. Interval: the 97.5 % interval of the paired differences. D: the nightly loss of a cell (1.7 % for cell
  G, 1.1 % for cells L and C). Verdicts: "loss" (the whole interval is below −D/2), "no loss of the nightly size"
  (the whole interval is above −D/2), "open" (the interval contains −D/2), "stable" (the whole interval is inside
  ±D/2).
- Pilot run: one run with tron's own attention timers (`TRON_ATTN_STATS=1`). It gives the time of one
  software-attention layer. It is not counted as a rate.
- Sampler: the Linux profiler `perf`, attached to a run. The stack pointer sampler records the stack pointer of
  the workers. The memory sampler records single reads and writes with their data addresses.
- Listing: the instructions of a compiled function, printed by `objdump`.
- Talos: the service that stores the nightly results. Band: the normal range of a nightly series, as the nightly
  watch computes it [Ref2].
- Controlled test: a test that changes one thing and keeps the rest. Lead: an observation that fits a cause and
  does not show it, because more than one thing differs.
- us: microsecond. est.: estimate.

## 1. Context

### 1.1 The problem

| Night | Nightly package | Muse Glimmer, 8 users (TPS) | llama-3.1-8b, 32 users (TPS) | llama-3.1-8b, 8 users (TPS) |
|---|---|---|---|---|
| 2026-11-24 | 2026.11.24-0e37695a | 79.86 | 29.66 | 155.29 |
| 2026-11-25 | 2026.11.25-73ab1891 | 79.77 | 29.60 | 155.23 |
| 2026-11-26 | 2026.11.26-d78690db | 78.49 | 29.32 | 155.76 |
| 2026-11-27 | 2026.11.27-d78690db | 78.32 | 29.39 | 155.58 |
| 2026-11-28 | 2026.11.28-d78690db | 78.24 | 29.57 | 155.36 |

- The table shows the nightly machine andoria-b1a3 [Ref2].
- The normal value of Muse Glimmer is 79.75 TPS, and the normal value of llama-3.1-8b with 32 users is 29.68 TPS.
  Each is the median of the 14 nights before the change. The band of a series is its normal value ± 0.75 %: 79.15
  to 80.34 TPS for Muse Glimmer, and 29.46 to 29.90 TPS for llama-3.1-8b with 32 users [Ref2].
- Muse Glimmer lost 1.6 %, 1.8 % and 1.9 % in the three nights. All three values are below its band.
- llama-3.1-8b with 32 users lost 1.2 %, 1.0 % and 0.4 %. The first two values are below its band. The value of
  Nov 28 is inside its band again.
- The three packages of commit y hold three different rinzler files with the same functions at the same places
  [Ref14]. On andoria-11 the file of Nov 28 gave −0.92 % against nightly file x in cell L (interval −1.84 % to
  −0.01 %, 4 passes, "open") [Ref9].
- The first low night is the first night whose build holds PR 5022 and 5 other commits. jhan expected no change on
  the AMD machine from PR 5022, because the AMD CPU has no AMX [Ref1].

### 1.2 What PR 5022 changed in the layout of the program

PR 5022 lets the AMX attention path serve the shape of Muse Glimmer (kv_mul 16). It changed two sizes on the way.

- **The TLS block grew by 2,048 bytes.** The file `amx_attn.cpp` holds a thread-local table of 2,048 bytes inside
  a function template. PR 5022 uses the template for a second shape, so the program holds the table twice [Ref3].
  The TLS block went from 14,464 to 16,512 bytes in our builds, and from 17,856 to 19,968 bytes in the nightly
  files [Ref4].
- **The stack frame of Muse Glimmer's attention kernel grew by 4,416 bytes.** The AMX branch is now compiled into
  this kernel on every CPU. The frame went from 9,408 to 13,824 bytes, and the function from 10,119 to 13,181 bytes
  [Ref5].
- The llama-3.1-8b kernel held the AMX branch before. PR 5022 changed that branch. The frame went from 10,688 to
  10,752 bytes, and the function grew by 42 bytes [Ref5].
- The AMD CPU never runs the AMX branch. A run-time check skips it. The instructions of the AVX dot-product loop
  are the same before and after PR 5022 [Ref5] [Ref6].

### 1.3 What the fix must reach

- **G1.** Muse Glimmer with 8 users and llama-3.1-8b with 32 users are inside their bands on the nightly machine.
- **G2.** The speed of the attention kernel no longer depends on the layout of a build: the TLS size, the stack
  frames of the callers, and the layout of the kernel frame.
- **G3.** Nothing else gets slower: the control cell, TTFT, and the AMX path on the Intel CPU.
- Not a goal: the processor mechanism behind the slow zone. Not a goal: a tuned layout for other CPU models. Not a
  goal: a change of the AMX path.

## 2. Test results that the plan rests on

All tests ran on 2026-11-28 on andoria-07 and andoria-11 (each 2 AMD EPYC 9654 CPUs, 8 FPGA cards, no root). The
result page holds every number with its chart [Ref7]. During the runs all CPUs of a machine were 0.02 % to 0.11 %
busy before each run, and no other account was logged in [Ref7].

### 2.1 What repeats, cell by cell

| Machine | Comparison | Cell G | Cell L | Cell C |
|---|---|---|---|---|
| andoria-07, 4 passes | nightly file x to y | −2.87 % (−3.06 to −2.68), "loss" | not run | not run |
| andoria-07, 4 passes | our build X to Y | −0.13 % (−0.44 to +0.18), "no loss of the nightly size" | not run | not run |
| andoria-11, 8 passes | nightly file x to y | −1.96 % (−2.46 to −1.47), "loss" | −1.10 % (−1.28 to −0.92), "loss" | +0.04 % (−0.54 to +0.61), "open" |
| andoria-11, 4 passes | our build X to Y | +0.05 % (−1.17 to +1.27), "open" | −3.38 % (−3.84 to −2.92), "loss" | +0.13 % (−0.05 to +0.31), "stable" |
| andoria-11, 8 passes | two copies of nightly file x | +0.03 % | −0.10 % | +0.06 % |

- These are level L2 results with the decision rule [Ref8] [Ref9].
- **Cell G.** The nightly files show the loss on both machines. Our builds of the same commits do not show it.
- **Cell L.** It ran on one machine only. andoria-07 has one bad memory module and moves about 40 % less memory per
  CPU socket, so cell L is too heavy for it [Ref10]. On andoria-11 the nightly files show a loss of 1.10 %, and
  our builds show a larger loss of 3.38 %.
- At level L3 (runtron with our builds) the loss did not appear on either machine [Ref7].

### 2.2 In cell G the loss sits in the software-attention layers

| Per decode step, cell G, andoria-07 | Nightly file x | Nightly file y | Our build X | Our build Y |
|---|---|---|---|---|
| Decode step (us) | 12,183 | 12,476 | 12,182 | 12,216 |
| One software-attention layer (us) | 222.6 | 230.1 | 222.6 | 223.5 |
| One FPGA-attention layer (us) | 202.4 | 202.5 | 202.4 | 202.3 |
| Attention compute, sum of all workers (ms) | 74.6 | 74.6 | 74.5 | 75.1 |
| Wait for the slowest attention section, sum of all workers (ms) | 19.8 | 31.0 | 20.1 | 20.8 |

- These are tron's own attention timers [Ref11]. A layer time is the mean over the layers of that kind that have
  a measured period: 39 software-attention layers and 12 FPGA-attention layers. The last layer has none.
- The sum of the compute time does not grow. The layer waits longer for its slowest section. A trace shows the
  same: the slowest section of a layer ends 3.4 us later in nightly file y [Ref7].

### 2.3 The position of the worker stack frames decides

The glibc setting moves the stack frames of a file without a change of the file.

| File, cell G, andoria-07 | glibc setting (bytes) | Position | One software-attention layer (us) | TPS |
|---|---|---|---|---|
| Our build X | 512 (default) | 768 | 225.5 | 78.72 |
| Nightly file x | 512 (default) | 1472 | 225.6 | 78.64 |
| Our build Y | 512 (default) | 2496 | 227.0 | 78.28 |
| Nightly file y | 512 (default) | 3136 | 234.2 | 76.56 |
| Our build Y, moved to the position of file y | 3,968 | 3136 | 234.1 | 76.51 |
| Nightly file y, moved to the position of build Y | 1,152 | 2496 | 226.4 | 78.43 |
| Nightly file y, one memory page lower (control) | 4,608 | 3136 | 233.7 | 76.62 |

- Each file takes the speed of the position that it is moved to [Ref12]. andoria-11 repeats this in cell G and in
  cell L [Ref13].
- These runs had the stack pointer sampler attached. It adds est. 3 us per layer, so the values are higher than in
  section 2.2.
- **What this test isolates.** The setting moves every stack slot of every thread of the engine by the same number
  of bytes. So the test shows that the speed depends on the place of stack data inside a memory page. It does not
  show which stack data counts.
- **The position formula.** position = (C − TLS size − (glibc setting − 512) − frame size of the kernel)
  modulo 4096. C is 64 for the Muse Glimmer kernel and 256 for the llama-3.1-8b kernel.
  - C is fitted to sampled stack pointers. For Muse Glimmer: 16 runs on andoria-07 with the files x, y, X and Y and
    10 settings from 512 to 4,608 bytes, and 5 runs on andoria-11. For llama-3.1-8b: 5 runs on andoria-11 with the
    files y and Y only. The sampled position matched the formula in all 16 runs on andoria-07 [Ref12] and in the
    runs on andoria-11 [Ref13].
  - Assumptions: glibc 2.35, thread stacks that start at a memory page boundary, and unchanged stack frames of the
    callers between the thread start and the kernel. C holds these frames.
  - A new commit or a new compiler can change C. For the llama-3.1-8b kernel of commit x no stack pointer was
    sampled. So a predicted position is checked with one sampled run before it is used (steps S0 and S1).

### 2.4 Where the two work arrays lie

The listing of our builds shows where the two work arrays lie in the kernel frame [Ref6].

| Kernel | Build | Frame (bytes) | `s_pages` starts at frame byte | `dot_q` starts at frame byte | Distance of the two arrays (bytes) |
|---|---|---|---|---|---|
| Muse Glimmer | X | 9,408 | 576 | 5,248 | 4,672 |
| Muse Glimmer | Y | 13,824 | 1,472 | 9,664 | 8,192 |
| llama-3.1-8b | X | 10,688 | 2,432 | not read in the loop | |
| llama-3.1-8b | Y | 10,752 | 2,496 | not read in the loop | |

- In Muse Glimmer each array has 4,096 bytes. In build Y their distance is 8,192 bytes, so both have the same
  offset. In build X their offsets differ by 576 bytes.
- In llama-3.1-8b `s_pages` has 1,024 bytes. The compiler keeps the 4 query vectors in CPU registers, so the inner
  loop reads no `dot_q` from the stack.
- The nightly file of a commit holds the kernel of our build of that commit: the position-independent parts of
  the function (63 % to 67 % of its bytes) are found in the nightly file in the same order [Ref14].
- **The offsets are also measured directly.** Seven stored runs of cell G have memory samples: the files x, X, y
  and Y at their default setting, and three moved runs. For each worker the lowest sampled data address of the
  query loads and of the score stores gives the start of `dot_q` and of `s_pages`. The offset of `dot_q` equals
  (position + frame byte) modulo 4096 for 127 to 133 of the 133 workers of a run. The offset of `s_pages` equals
  it for 105 to 118 workers. Every other worker lies 64 to 256 bytes behind that offset: it has no sample of the
  first values of the array. No worker lies before the offset, and every worker has 20 samples or more of each
  kind [Ref25].

A scan moved nightly file y through 32 positions in cell G on andoria-07, without a sampler [Ref15]. The table
gives each position as the offset that both arrays have at it:

| Offset of both arrays (bytes after a memory page boundary) | One software-attention layer (us) |
|---|---|
| 0, 128, 256, 384, 512, 640 | 226.8, 228.6, 224.5, 227.3, 229.2, 226.5 |
| 768 to 3,584 (23 offsets) | 221.4 to 222.9, median 222.1 |
| 3,712, 3,840, 3,968 | 223.2, 224.3, 222.6 |

- The slow zone covers the positions at which the arrays start 0 to 640 bytes after a memory page boundary.
  Nightly file y has offset 512, the slowest one.
- The scan moved all stack data together. The offset of the arrays is one way to name a position. The table does
  not show that the arrays are the cause.

```
high addresses
+-------------------------------------------+
| TLS block of the program                  |
|   17,856 bytes in nightly file x          |
|   19,968 bytes in nightly file y          |
+-------------------------------------------+
| stack frames of the callers               |
+-------------------------------------------+
| stack frame of the attention kernel       |
|   dot_q   (copies of the query vectors)   |
|   ...     (other stack slots)             |
|   s_pages (scores of one KV page)         |
+-------------------------------------------+  <- stack pointer
low addresses

Every size above a stack slot moves the slot.
The offset of an array = its start address modulo 4096.
```

### 2.5 Hypothesis: the two work arrays are the cause

| Runs with the stack pointer sampler, cell G, andoria-07 | Offset of `s_pages` | Offset of `dot_q` | Arrays in the slow zone | One software-attention layer (us) |
|---|---|---|---|---|
| Files x and X at their own positions | 2,048 and 1,344 | 2,624 and 1,920 | none | 225.6 and 225.5 |
| Files y and Y at position 2496, file y at position 1152 | 3,968 and 2,624 | the same | none | 226.1 to 227.1 |
| Files x and X moved to position 3456 | 4,032 | 512 | `dot_q` | 228.8 to 229.9 |
| Files y and Y at position 3136 | 512 | 512 | both | 233.7 to 234.2 |

- The comparison is with the fast runs of the same commit. With `dot_q` alone in the slow zone the layer is est.
  3.7 us slower. With both arrays in it the layer is est. 7.4 us slower [Ref12].
- In rows 3 and 4 the thread stacks start at the same place modulo 4096. The builds of commit x lose about half as
  much there as the builds of commit y. The two commits differ in the layout of the kernel frame. This fits a
  cause inside the kernel frame.
- These points are leads. In every run all other stack slots moved too, and the two commits also place other
  slots of the kernel differently.
- **Hypothesis H0: the offsets of `s_pages` and `dot_q` cause the slow zone, and each array adds its part.** The
  controlled test is step S3: one array moves, and the other array and the frame stay.

### 2.6 A counted test of the glibc setting in cell G

| Arm, cell G, andoria-07, 4 passes | TPS | Against nightly file x |
|---|---|---|
| Nightly file x | 79.83 | |
| Nightly file y | 77.11 | −3.41 % (−3.65 to −3.16), "loss" |
| Nightly file y with the glibc setting 1,152 | 79.59 | −0.29 % (−0.41 to −0.18), "no loss of the nightly size" |

- The glibc setting alone brings nightly file y back by 3.22 % (interval +2.90 % to +3.54 %) [Ref16]. This isolates
  the effect of the setting, which moves all stack data. It does not isolate an array.
- 0.29 % is left. The setting put the arrays at offset 3,968, the edge of the fast range. In the scan that offset
  is 0.6 us (0.3 %) above the median of the fast range. Hypothesis: this is a part of the rest.

### 2.7 llama-3.1-8b: a position effect exists, and it does not explain the loss

| File, cell L, andoria-11 | Position | Offset of `s_pages` | One software-attention layer (us) | TPS |
|---|---|---|---|---|
| Nightly file x (default) | 384 | 2,816 | 944.3 and 941.9 | 29.89 |
| Nightly file y | 768 | 3,264 | 953.2 | |
| Nightly file y (default) | 2304 | 704 | 954.5, and 957.5 and 959.3 with the sampler | 29.62 and 29.56 |
| Our build Y, moved to that position | 2304 | 704 | 958.2 with the sampler | 29.60 |
| Nightly file y | 256 | 2,752 | 962.0 | |
| Nightly file y | 1280 | 3,776 | 965.7 | |
| Nightly file y | 3328 | 1,728 | 969.1 | |
| Nightly file y | 2816 | 1,216 | 973.4 | |
| Nightly file y | 3840 | 2,240 | 976.8 | |
| Nightly file y | 1792 | 192 | 987.4 | |
| Our build Y (default) | 1664 | 64 | 988.7 with the sampler | 28.69 |
| Nightly file y, moved to that position | 1664 | 64 | 995.8 with the sampler | 28.56 |

- These are single pilot runs, except the TPS values, which come from counted passes or from the runs with the
  sampler [Ref13] [Ref17] [Ref9].
- The positions 1664 and 2304 are sampled. The other positions of file y follow from the formula with the same
  file. The position of nightly file x (384) is a prediction: no stack pointer of commit x was sampled in this
  cell.
- The position moves the layer time by est. 3.6 % over the 8 tested positions of file y.
- The two slowest positions have `s_pages` 64 and 192 bytes after a memory page boundary. That is inside the slow
  zone of Muse Glimmer. Hypothesis: the same cause acts in both kernels. No test shows it.
- Outside that zone the times are uneven (953 us to 977 us), and the offset of `s_pages` does not order them.
- Nightly file y sits near its fastest tested position. It is still est. 1.2 % slower than nightly file x.
- Our build Y sits at the slowest tested position. This fits its loss of 3.38 % in section 2.1.
- **Insufficient data** for the 1.1 % loss of this cell. Only 8 of 64 positions were tested, each once. The
  measurement that resolves it is step S1: a scan of all 64 positions of both nightly files, and then counted
  passes at the selected position.

### 2.8 What the listings of the llama-3.1-8b kernel add

I compared the listings of our builds X and Y on 2026-11-28. No machine ran for this [Ref6].

- The dot-product block is the same in both builds. Only the frame byte of `s_pages` differs.
- Around it the compiler chose other registers and other stack slots. Of 2,264 instructions in build X and 2,258
  in build Y, 1,872 are equal after a shift of all stack references by 64 bytes. 2,134 are equal when stack slots
  and general registers are ignored.
- So the frame of build Y is not the frame of build X moved by 64 bytes. The stack slots moved by different
  amounts.
- The loop that runs once per key token lists 235 instructions in build X and 237 in build Y. Build Y reads a
  stack slot 18 times there, and build X 17 times. The listing covers several paths of the loop. It does not show
  how many instructions run per key token.
- A profile of nightly file x against y in cell L gave 1,725.7 against 1,738.0 million instructions per decode
  step inside the kernel (+0.7 %), 3,315 against 3,287 million cycles inside the kernel, and 91.7 against 121.8
  million cycles in the function in which workers wait for the slowest section. The ranges of the 8 profiles per
  file overlap for both cycle values, and no range was computed for the instructions. So none of these differences
  is shown [Ref18].
- The start address of the kernel modulo 64 is 48 in nightly file x, and 0 in nightly file y and in both our
  builds [Ref14].

These points are leads. They give four hypotheses for the part of the llama-3.1-8b loss that is not explained.
Each has a controlled test in the plan.

| # | Hypothesis | Lead | Controlled test |
|---|---|---|---|
| H1 | Nightly file y has a position at which it is as fast as nightly file x. | 8 of 64 positions are tested. | Step S1: a scan selects a position, and counted passes test it against file x. |
| H2 | Stack slots outside `s_pages` count. | The uneven times outside the slow zone. | Step S6, test T-frame: the kernel frame moves, and the arrays stay. |
| H3 | The generated code of the kernel of commit y is slower. | The listing difference and the instruction counts of the profile. | Step S6, test T-commit: the commits x, a, b, y with equal placement. Then test T-instr: executed instructions per decode step. |
| H4 | The place of the code counts. | The start address 48 against 0. | Step S6, test T-code: one source, built with the kernel at two start addresses. |

### 2.9 What is not known

- **The processor mechanism.** Memory samples show that reads of key rows miss the first-level cache in 8.7 % to
  9.4 % of the cases at the slow position, against 4.5 % to 4.7 % at the fast position. Reads served from the
  cache of another core are 580 to 664 samples against 125 to 136 [Ref19]. Hypothesis: the hardware prefetch of key
  rows works less well at the slow positions. The counters that would test it need root.
- **Other CPU models.** All measurements are from the AMD EPYC 9654. No position test ran on an Intel CPU.
- **Why the level L3 control of the first look differed.** It did not repeat [Ref7].

## 3. Design of the fix

The design rests on hypothesis H0. Step S3 tests H0 before any PR code is written. If H0 fails, this design is
not used, and the plan returns to analysis.

### 3.1 Requirements

| # | Requirement | Reason |
|---|---|---|
| R1 | The offsets of `s_pages` and `dot_q` are constants of the source. | Goal G2. |
| R2 | The constants come from measured fast offsets. A note in the source names the measurement. | A reader must be able to repeat the choice. |
| R3 | The kernel computes the same values as before. | The change moves data. It changes no arithmetic. |
| R4 | No added work per visit: no added fill, copy or stack slot access in the loops. | The kernel runs once per KV page and query token. |
| R5 | One rule for all model shapes that use the kernel, or a stated limit to one shape. | The kernel is one template. |
| R6 | A test fails when the placement breaks. | A later change must not undo the fix without a signal. |

### 3.2 The change

**The final form (build F).** The two work arrays get a wrapper type. The wrapper is aligned to a memory page, and
it holds unused bytes in front of the array. So the array starts at a constant offset in every build. The two
arrays are local variables of `apply_page_tok` today [Ref20].

```cpp
// Note [Placement of the attention work arrays]
// (a new note in self_attention.hpp)
// A work array that starts `offset` bytes after a memory page
// boundary.
template <typename T, size_t offset>
struct alignas(memory_page_bytes) page_placed {
  static_assert(offset > 0 && offset < memory_page_bytes);
  static_assert(offset % alignof(T) == 0);
  page_placed() {}                 // `lead` stays unwritten
  // `make` returns a T. The value is built in place, with no copy.
  template <typename Make>
  explicit page_placed(Make&& make) : value(make()) {}
  std::byte lead[offset];
  T value;
};

// In apply_page_tok, in place of the two local arrays of today.
page_placed<tensor<operation_kv_mul, page::page_size>,
            work_array_offset> s_block;
auto& s_pages = s_block.value;
// dot_q: the lambda that builds the std::array of dotters today
// becomes the `make` argument of its wrapper.
```

- The compiler must align the kernel frame to 4,096 bytes for these objects. Today the frame is aligned to 64
  bytes [Ref6].
- No constructor writes `lead`. The default constructor is written out for this reason: no form of
  initialization may fill `lead` with zeros on every visit.
- The dotters have no default constructor. The wrapper takes the function that builds them, and the language
  rule for a returned value builds them in place (requirement R4).
- `work_array_offset` is a constant. The first candidate is 2,048 bytes. In the scan of section 2.4 it lies 1,280
  bytes above the lower end of the fast range and 1,536 bytes below its upper end. Step S3 measures the constant
  for each shape. If the two shapes need different values, the constant becomes a value per kv_mul.
- For llama-3.1-8b the compiler keeps the query vectors in registers today. The listing of build F must show the
  same. If the wrapper breaks this, `dot_q` stays a plain local for that shape.

**The experimental form (build E).** Build E must place each array at any offset with one binary. A compile-time
offset cannot do this, so build E uses raw storage and an offset that is read once at start.

```cpp
// Build E only. probe.s_offset and probe.q_offset are read once
// at start: multiples of 64 from 0 to 4,032.
using s_t = tensor<operation_kv_mul, page::page_size>;
alignas(memory_page_bytes)
    std::byte s_raw[memory_page_bytes + sizeof(s_t)];
s_t& s_pages = *new (s_raw + probe.s_offset) s_t;

// Only for a shape whose kernel reads dot_q from the stack:
alignas(memory_page_bytes)
    std::byte q_raw[memory_page_bytes + sizeof(q_t)];
q_t& dot_q = *new (q_raw + probe.q_offset) q_t{dotter_t(/*head 0*/),
                                               /* ... */};
static_assert(std::is_trivially_destructible_v<s_t>);
static_assert(std::is_trivially_destructible_v<q_t>);
```

- **One frame layout.** Both buffers have a fixed size and a fixed place in the frame. Only a pointer changes with
  the offset. So the other stack slots stay where they are when an array moves.
- **Alignment.** Both array types are aligned to 64 bytes. The start code refuses an offset that is not a multiple
  of 64. Offset 0 is allowed in build E.
- **Lifetime.** The placement `new` starts the life of the object in every visit. Both types have trivial
  destructors, and the two asserts check it. If an assert fails, build E calls the destructor at the end of the
  visit.
- **Direct construction.** The `new` expression lists one dotter per query head, built from its constructor
  arguments. No dotter is copied.
- **The first fill of `s_pages`** stays the one of today.
- **llama-3.1-8b.** `dot_q` stays a plain local in build E, so that the compiler keeps the query vectors in
  registers. Only `s_pages` gets raw storage there.
- **Limit of build E.** Its kernel addresses the arrays through a pointer, and not from the stack pointer. So
  build E is compared with itself at different offsets. Its level against other builds is a lead only.

**How the real addresses are verified.** A unit test and a sampled stack pointer do not show where the optimized
loops read and write. Two checks do, for builds E and F:

1. The listing. `kernel-listing.py` prints the frame, the store of the scores, the loads of the query vectors (or
   the note that they come from registers), and the instruction counts of the loops [Ref6]. It is extended to set
   two builds of one shape side by side: the dot-product block and the blocks that multiply the scores with the
   values must hold the same instructions apart from address operands. The fill of `s_pages` must appear once. The
   loop per key token must not read or write more stack slots than before.
2. Memory samples of a run, read by `array-address-check.py` [Ref25]. Today the tool knows four binaries of cell
   G. It is extended before step S3:
   - **The exact binary.** The start of the kernel comes from the symbol table of the binary under test. The
     places of its store and load instructions come from the listing of that same binary (check 1). The run record
     proves by the sha256 that the engine ran this file.
   - **Cell L.** The llama-3.1-8b kernel has four score stores, and the tool takes all four. When the listing
     shows that the query vectors come from registers, the tool reports the query loads as "not applicable", and
     the listing is the evidence for them.
   - **Every worker.** For each worker and array the tool takes the lowest sampled address, rounds it down to 64
     bytes, and gives its forward distance from the expected offset modulo 4096. It prints all workers by
     distance.
   - **Too few samples.** A worker with fewer than 20 samples of an array is not counted, and it is reported
     apart. If fewer than 90 % of the workers are counted, the result is "not decided", and the run is repeated
     with a longer sampling time.
   - **The rule.** "Pass": more than half of the counted workers have the distance 0, and no counted worker has a
     distance above 256 bytes. "Fail": every other decided case.
   - On the 7 stored runs of cell G this rule gives "pass" for both arrays. All 133 workers are counted in each
     run, and the distances are 0 to 256 bytes (section 2.4).

The profile of executed instructions is a diagnosis. It is no acceptance check. The report gives the
instructions per decode step inside the kernel for the base build and for the fixed build, each from 8 profiles
with its range [Ref22]. Whether the change costs speed is decided by counted comparisons of the two builds at
equal settings (check A6).

**Stack margin.** The frame of Muse Glimmer's kernel grows from 13,824 bytes to est. 24,576 bytes. The alignment
of the frame to a memory page can cost up to 4,095 bytes more. So one call needs at most est. 15 KB more stack
than today. Step S0 reads the stack size of the workers and of the thread that runs the model from the mapping
list of a running engine, and the report states the margin.

**Unit test.** A helper calls the wrapper from 8 different stack depths and checks that the address of `value`
modulo 4096 equals the constant each time. The test fails when the wrapper type loses its alignment or its lead
(requirement R6). It does not show where the kernel of a shipped build reads. Check A8 of section 6 does that.

### 3.3 Options that were considered

| Option | Keeps the arrays in place when the TLS size changes | ... when a caller's frame changes | ... when the kernel frame changes | Verdict |
|---|---|---|---|---|
| A. Wrapper with a constant offset in the kernel frame (section 3.2) | yes | yes | yes | Chosen, if step S3 confirms H0. |
| B. The arrays in the per-worker scratch memory of the model (`attn_accum`), with the same wrapper | yes | yes | yes | Not chosen first. It needs a reference through three call levels. It is the fallback when the compiler handles option A badly. |
| C. A constant stack start for every thread (a fixed shift at thread start) | yes | no | no | Not enough alone. PR 5022 also changed the distance of the two arrays from 4,672 to 8,192 bytes. It is the addition when step S3 shows that stack data outside the two arrays counts. |
| D. The glibc setting in the environment of the service | for one file only | no | no | Not chosen. The right value depends on the file and changes with every build. |
| E. Take back the two sizes of PR 5022 | no | no | no | Not chosen. The stack data returns to the old place today, and any later change moves it again. |
| F. Two versions of the kernel, with and without the AMX branch (the candidate of the debug plan [Ref1]) | no | no | no | Does not fix the position. It stays a candidate for hypothesis H3. |
| G. Find the processor mechanism first | | | | Not needed for the fix. Checks A4 and A8 of section 6 test the independence and the placement directly. |

### 3.4 What the change does not cover

- **Other stack slots of the kernel.** With a frame aligned to a memory page they no longer move with the TLS
  size. Their place is then the one that the compiler chooses, and a change of the kernel can move it. No test
  shows yet whether they count. For llama-3.1-8b it is hypothesis H2.
- **The place of the code** (hypothesis H4) and the generated code (hypothesis H3).
- **Other functions.** No other function showed a loss in the profiles [Ref7].
- **Other CPU models.** The constant is measured on the AMD EPYC 9654.

## 4. Test design

### 4.1 Machines

| Role | Needs | Which machine |
|---|---|---|
| AMD test machine T | AMD EPYC 9654, 8 FPGA cards, cards open to the account, a healthy memory system for cell L, no other user during a session | One of the machines that jhan named for this work, chosen in step S0 |
| Second AMD test machine (optional) | the same, cell G only is enough | Another machine of that list |
| Build machine | the tool chain of the earlier builds (clang 19, preset `native`) | sw-dev-01. delphi-3b35 only by decision 6 |
| Intel test machine | the Intel check, the AMX test cases | delphi-3b35, our half of the cards (`--instance 1,2`) |

- **AMD machines.** No andoria machine is used unless jhan names it. For this work jhan named, on 2026-11-28:
  andoria-07 first, and then the shared machines andoria-11, andoria-02, andoria-09, andoria-14 and andoria-16,
  each only when nobody uses it [Ref26]. The handoff file beside this plan quotes jhan's words and gives the
  rules for the choice. No other andoria machine is used.
- **History, not a rule.** On 2026-11-28 andoria-11 met all needs of machine T, and andoria-07 met the needs for
  cell G only [Ref10]. Step S0 reads the state again.
- **Build machine.** The builds run on sw-dev-01. jhan's written instruction for tron builds names this machine
  [Ref27]. The earlier builds X, A, B and Y were made on delphi-3b35, and binaries from there ran unchanged on the
  AMD machines [Ref10] [Ref21]. Whether a build from sw-dev-01 gives the same kernel and runs on the test
  machines is not known. Step S0 tests it before any build that counts. If the test fails, the implementer stops
  and asks jhan. Builds on delphi-3b35 are an exception that needs jhan's choice (decision 6).
- The nightly machine andoria-b1a3 and the Intel CI machine delphi-3bda are not used.
- Rules 1, 3, 6, 7, 8 and 9 of the debug plan hold here too [Ref1]. In short: only differences inside one machine
  are read, the arms alternate inside one session, every run proves which file ran, a run counts only when the
  whole load ran, and the machine is left as it was.
- Before every run the load of the machine is measured and stored. A run does not start when another account is
  logged in or a process of another account uses more than half a CPU. The report gives the load.

### 4.2 Builds and arms

| Name | What it is | Exists | Used in |
|---|---|---|---|
| x | Nightly file of Nov 25. The speed to return to. | yes | S1, S3, S5 |
| y | Nightly file of Nov 26. The slow file. | yes | S1, S3, S5 |
| X, A, B, Y | Our builds of the commits x, a, b, y | yes | S6 |
| E | Experimental build: commit y with the experimental form of section 3.2. It is never merged. | no | S2, S3 |
| M | Base build: our build of the commit of tron main on which the PR is based | no | S4, S5, S7 |
| F | Fixed build: build M with the final form of section 3.2. This is the PR. | no | S4, S5, S7 |
| M-default, M-fast, M-slow, F-default, F-fast, F-slow | Builds M and F started with one of three glibc settings: the default (512 bytes), and for each cell the settings at which build M is fastest and slowest (step S5). | no | S5 |

- All our builds use the recipe of the earlier builds: clang 19, preset `native`, `TRON_AMX_DISPATCH=ON`, two
  models [Ref21]. On 2026-11-28 one such build took 748 s to 796 s on delphi-3b35. These times are history, and
  they are the base of the estimates below. The build time on sw-dev-01 is not known.
- Build E is based on commit y so that it differs from our build Y by the experimental form alone.

### 4.3 Read-outs

- **Counted read-out:** decode TPS of a cell at level L2, with the read-out of the nightly test (generated tokens
  896 to 1024 of each request, 4 rounds per run) [Ref22]. TTFT is recorded for every counted run.
- **Pilot read-out:** the time of one software-attention layer from tron's attention timers. On 2026-11-28 one
  such run took est. 56 s in cell G and est. 96 s in cell L [Ref15] [Ref17].
- **Position read-out:** the stack pointer inside the kernel (hook `PERFSP` of the run script [Ref22]).
- **Address read-out:** the data addresses of the score stores and of the query loads (hook `PERFMEM` and
  `array-address-check.py` [Ref25]).
- Runs with a sampler are extra runs. They are never part of a counted pass or of a pilot comparison, because a
  sampler adds time.

### 4.4 Rules

1. **Counted comparison.** The decision rule of the debug plan is used unchanged: 4 passes, one more block of 4
   passes when a cell is open, 97.5 % intervals, −D/2 = −0.85 % for cell G and −0.55 % for cells L and C [Ref1].
   A two-sided counted comparison is judged like cell C: "stable" when the whole interval is inside ±D/2.
2. **Pilot comparison.** It compares two arms or two settings by the time of one software-attention layer.
   - It has 4 fresh pairs of pilot runs, and once 4 more when it is open. The order inside a pair alternates.
   - The interval is the 97.5 % interval of the paired differences, with the factors of the decision rule: mean
     ± 2.09 × sd for 4 pairs, and mean ± 1.00 × sd for 8 pairs.
   - The limit T is the layer time that equals D/2 of the cell. Cell G: 0.85 % of the decode step of 12,183 us is
     103.6 us, over 39 software-attention layers 2.66 us, rounded down to 2.6 us. Cell L: 0.55 % of 31,260 us is
     171.9 us, over 32 layers 5.37 us, rounded down to 5.3 us.
   - Verdicts: "differs" (the whole interval is outside ±T), "same" (the whole interval is inside ±T), "open" (all
     other cases). A comparison that is open after 8 pairs stays open, and the report gives its interval.
3. **Exploring scan.** One pilot run per setting, in random order. A scan decides nothing. It selects settings for
   a pilot comparison or for counted passes, and these use fresh runs. So the fastest of many single runs is never
   taken as a result.
4. **Reference runs.** Every queue runs nightly files x and y at their default setting at its start, in its middle
   and at its end. If the three runs of one file span more than T, the queue is noisy. Then the load records are
   read, and the queue runs once more. If it is noisy again, the step stops and the report goes to jhan.
5. **Selection from a scan.** The selected setting is the one with the lowest (or highest) layer time among the
   settings whose two neighbours differ from it by at most T. A single point that stands alone is not selected.
   If no setting meets this condition, the scan runs once more, and the selection uses the mean of the two runs
   of each setting. If still no setting meets it, nothing is selected. The step that needs the selection then
   reports "no stable setting" and follows its own rule for that case.
6. The read-outs, the settings and the rules of a step are fixed before the step runs. A step that is changed
   during its run is run again.

## 5. The plan

```
S0  prepare: machine, files, source, build machine
S1  cell L, nightly files: scan, then counted    no build
S2  build E (each array at an offset set at start)
S3  controlled tests of H0 with build E
 |
 +-- the arrays do not carry the effect --> stop: new analysis
 +-- stack data outside the arrays counts -> S3d, then S3c again
 +-- H0 confirmed, build E position-free --> S4
 |
S4  constants, builds M and F, listings, tests, same tokens
S5  counted acceptance on machine T
 |
 +-- a check of cell G fails --> stop: report to jhan
 +-- a check of cell L fails --> S6 (second stage)
 |
S7  Intel check on delphi-3b35
S8  pull request (needs jhan's go)
S9  nightly after the merge: the confirmation
```

### S0. Prepare

1. Read the newest nightly numbers of both series and the commit of that nightly [Ref2].
2. Choose machine T from jhan's list, in jhan's order (section 4.1), by a passive inventory. It starts nothing:
   logins, processes and engines, open cards, huge pages, the CPU model, the memory per CPU socket, and the error
   counters of the kernel (`machine-profile.sh` [Ref22]). The memory read throughput of andoria-07 and andoria-11
   is known from 2026-11-28 [Ref10].
3. On the chosen machine only, and after a load check that finds no other user: one run of `membw.sh`. This is no
   passive step. The script compiles a small program under `/var/tmp/jhan` and reads memory with up to 72 threads
   for 3 s per step, est. 1 minute in all [Ref22]. A machine below est. 300 GB/s per CPU socket is not used for
   cell L [Ref10].
4. Check that the nightly packages of Nov 25 and Nov 26 and our four builds are still in the shared folder, with
   their sha256 values [Ref22].
5. Fetch tron main. Compare the attention kernel sources of main and commit y. A difference is noted and decides
   the base of build E.
6. **Build machine check.** Build commit y on sw-dev-01 with the recipe of section 4.2. Compare it with our build
   Y: the listings of both kernels (`kernel-listing.py`), the TLS size, and a short run of the binary on machine T
   and on delphi-3b35. If all agree, sw-dev-01 makes the builds E, M and F. If not, the implementer stops and
   asks jhan (decision 6).
7. Read the stack size of the workers and of the thread that runs the model (section 3.2).
8. Every position that a later step predicts with the formula of section 2.3 is checked first with one run with
   the stack pointer sampler. This holds for every new build and for nightly file x in cell L.

### S1. Cell L with the nightly files (est. 4.3 hours on machine T, est. 0.6 hours more for a second candidate)

- **S1a, positions.** One run of nightly file x and one of nightly file y in cell L with the stack pointer
  sampler. They give the constant C of both commits for this kernel.
- **S1b, exploring scan.** Pilot runs of nightly files x and y at all 64 positions (steps of 64 bytes), once each.
  The two files alternate. The step runs without attention while build E is written.
- **S1c, counted test of H1.** Rule 5 selects the fastest position of file y. Then counted passes run in cell L
  with three arms: file x, file y, and file y with the glibc setting of the selected position (the moved file y).
  Three results are read from the same passes:

  | # | Pair | Needed for "H1 confirmed" |
  |---|---|---|
  | 1 | file x to file y | "loss": the session shows the loss |
  | 2 | file y to the moved file y | the whole interval is above 0: the same file is faster at the selected position |
  | 3 | file x to the moved file y | "no loss of the nightly size": the loss is gone at that position |

  - All three hold: H1 is confirmed. The loss of this cell is a stack position effect.
  - Result 1 is not "loss": the session does not show the loss, so H1 is not tested. S1c runs once more on
    another day. If the loss is absent again, the report says so, and H1 is "not decided".
  - Result 1 holds, and result 3 is "loss": this candidate is rejected. The passes test this one position only.
    The other positions of the scan stay exploring results. One more candidate runs: the fastest position that
    rule 5 allows and that is no neighbour of the first. After two rejected candidates H1 is "not confirmed".
  - Every other case, and every needed result that is open after 8 passes: H1 is "not decided".
  - If rule 5 selects nothing, S1c does not run, and H1 is "not confirmed".
- The scan also gives the form of the two curves. It is recorded for step S6.

### S2. Build E (est. 2 hours with the writing, on the build machine)

- Write the experimental form of section 3.2 on commit y.
- Checks before any machine run:
  1. The listing check of section 3.2, build E against our build Y, for both kernels. For llama-3.1-8b the query
     vectors must stay in registers.
  2. The unit tests of tron pass on the build machine, and the AMX test cases pass on delphi-3b35.
  3. Same tokens: with 1 user and temperature 0, build E and our build Y write identical tokens for both models.
     This is the identity check of the earlier recipe [Ref23]. It runs on delphi-3b35 with AMX on and with AMX
     off.

### S3. Controlled tests of hypothesis H0 with build E (est. 3.3 hours on machine T)

In all runs of S3a and S3b the glibc setting is the default, so the kernel frame and all other stack slots stay
in place. Only the named array moves.

- **S3a, exploring scans.**
  - Cell G, both arrays at the same offset: 0 to 3,840 in steps of 256, and 128, 384, 640 (19 runs).
  - Cell G, `s_pages` alone, with `dot_q` at 2,048: the offsets 0, 128, 256, 384, 512, 640, 768 and 2,048 (8
    runs). Then `dot_q` alone, with `s_pages` at 2,048: the same 8 offsets.
  - Cell L, `s_pages`: 0 to 3,968 in steps of 128 (32 runs).
  - One extra run per cell with the memory sampler checks that the arrays lie at the configured offsets
    (section 3.2).
- **S3b, pilot comparisons** (rule 2). Each compares a slow offset with the candidate offset.

  | Comparison | "differs", and the slow offset is slower | "same" | "differs", and the slow offset is faster |
  |---|---|---|---|
  | Cell G, both arrays at 512 against both at the candidate | H0 is confirmed for Muse Glimmer. | Between these offsets the arrays change the layer time by less than T. H0 does not explain a loss of the nightly size. The plan stops, and the report goes to jhan. | The scan and the fresh runs disagree. The scan of S3a runs once more for this cell. If the sign stays, the plan stops with a report. |
  | Cell G, `s_pages` alone at 512 against the candidate | The offset of `s_pages` counts. | Its effect between these offsets is below T. Recorded. | Recorded. |
  | Cell G, `dot_q` alone at 512 against the candidate | The offset of `dot_q` counts. | Its effect between these offsets is below T. Recorded. | Recorded. |
  | Cell L, `s_pages` at its slowest scanned offset against its fastest (rule 5) | The offset of the score array counts in llama-3.1-8b. | Between these two offsets the score array changes the layer time by less than T. The test does not show where the position effect of section 2.7 comes from. The first PR is then limited to kv_mul 16 (decision 2), and step S6 follows for this model. | The scan of S3a runs once more for this cell. If the sign stays, it is recorded, and step S6 follows for this model. |

  - Both arrays get the wrapper in every case in which H0 is confirmed. The two single-array comparisons say
    which array carries how much. No array is removed from the change because of them.
  - The candidate offset of a shape is the middle of its longest unbroken range of fast offsets in S3a. "Fast"
    means at most T above the fastest offset.
  - If S3a gives no candidate offset for a shape, or rule 5 selects nothing, that shape gets no wrapper. For Muse
    Glimmer the plan stops with a report. For llama-3.1-8b step S6 follows.
- **S3c, independence from the stack position.** It runs in every cell whose shape has a chosen offset after
  S3b. Build E with the chosen offsets at 16 glibc settings (512 + k × 256 bytes, k = 0 to 15), as an exploring
  scan. Then one pilot comparison per cell: the slowest against the fastest setting of the scan. A shape without
  a chosen offset keeps its position effect, and S3c does not apply to it.
  - "same": build E does not depend on these settings.
  - "differs": stack data outside the two arrays counts. Step S3d follows.
- **S3d, only after "differs" in S3c.** The constant stack start of option C is added to build E, for the workers
  and for the thread that runs the model. S3c runs once more. If it gives "differs" again, the plan stops, and the
  report gives both scans.
- An open comparison after 8 pairs is reported as not decided. The plan does not go on to S4 on an open
  comparison of row 1 or of S3c.
- **Level, as a lead.** The reference runs give the layer time of files x and y in the same queues. The report
  states how build E compares. Only the counted step S5 decides the level.

### S4. Constants, base build and fixed build (est. 2 hours, on the build machine and machine T)

- Create the PR branch from tron main. Write the final form of section 3.2 with the constants of S3, the note,
  and the unit test. A shape gets the wrapper only if S3 gave it a constant. Such a shape is called a changed
  shape below.
- Build M and build F.
- Checks:
  1. The listing check of section 3.2, build F against build M, for the kernel of every changed shape (check
     A9). For an unchanged shape the listing must show an equal kernel in both builds.
  2. The unit tests pass, with the new placement test. The AMX test cases pass on delphi-3b35.
  3. Same tokens, build F against build M, on delphi-3b35 with AMX on and with AMX off (check A10).
  4. On machine T: one pilot comparison per cell of a changed shape, build F against build E at the chosen
     offsets. The verdict must be "same". If not, the difference between the generated code of E and F is read
     from the listings first.
  5. On machine T: the profile of executed instructions per decode step inside the kernel, build F and build M.
     It is a diagnosis and is reported (section 3.2).

### S5. Counted acceptance on machine T (est. 6.1 hours at most, and est. 5.1 hours more if a cell is open)

1. **The settings of each cell.** An exploring scan of build M over 16 glibc settings in cells G and L. Rule 5
   selects the fastest and the slowest setting of each cell. The third setting is the default (512 bytes), with
   which the service runs. If the default is the fastest or the slowest one, one arm serves both. Cell C uses the
   settings of cell L. If rule 5 selects nothing in a cell, check A2 cannot be read for that cell, and the report
   says so.
2. **Same tokens on the AMD machine.** Builds M and F with runtron, 1 user and temperature 0, both models (check
   A10).
3. **Counted passes.** Up to eight arms: x, y, M-default, M-fast, M-slow, F-default, F-fast, F-slow. Cells G, L
   and C. 4 rounds per run. A random arm order per cell and pass. Fresh engines for every run. On a machine
   without earlier results a second copy of file x is added as the same-build control [Ref1].
4. **Extra runs with a sampler**, after the counted passes, at the default and at the slow setting of the cell.
   For a changed shape: build F with the memory sampler and with the stack pointer sampler (check A8). For an
   unchanged shape: builds M and F with the stack pointer sampler. Their positions must be equal (section 6).
5. The checks of section 6 are read. If the optional second machine is free, cell G is repeated there.

### S6. Second stage for llama-3.1-8b

It follows when a check of cell L fails in S5, when S3b gives "same" or the opposite sign for the score array, or
when no offset can be selected for this model.

**What is known at that point**

| S1c: H1 | S3b, cell L | S5, cell L | Reading | Next |
|---|---|---|---|---|
| confirmed | the slow offset is slower | A3 to A6 pass | The loss was a stack position effect, and the change removes it. | Nothing. S6 is not needed. |
| confirmed | the slow offset is slower | A3 or A5 fails | The array has a good place, and the level of file x is not reached. Other stack slots, or the generated code of build F, are candidates. | T-frame. The listing check of F against M. |
| confirmed | "same" | not read | The offset of the score array does not carry the effect between the tested offsets. Other stack data is a candidate. | T-frame. If it finds no fast place: option C. |
| not confirmed | any | A3 or A5 fails | No tested position removes the loss. A cause outside the stack position is a candidate. | T-commit, then T-instr or T-code for the pair that it names. |
| not confirmed | any | A3 to A6 pass | Build F is at the level of file x, although no tested position brought file y there. Recorded. | The nightly after the merge decides (check A13). |
| any | any | A6 fails | The change costs speed in this model. | No PR that changes this kernel. T-frame. |
| not decided, or a case that is not listed | | | Not resolved. | The plan returns to analysis, and the report goes to jhan. |

**The controlled tests of this stage**

- **T-frame (hypothesis H2): the kernel frame moves, and the arrays stay.** The body of the kernel becomes a
  function of its own. The outer function holds the arrays and moves the stack by a number of bytes before the
  call. An experimental build reads this number at start. An exploring scan of 64 values in cell L selects the
  fastest and the slowest value, and a pilot comparison tests them. "differs" confirms H2. Then the fastest value
  becomes a constant of the fix, and S4 and S5 run again.
- **T-commit (hypothesis H3): the commit changes, and the placement stays.** The change of section 3.2 is applied
  to the commits x, a, b and y. The four builds run as arms in cells L and C with the decision rule. Every
  neighbouring pair gets its estimate, its interval and its verdict, as in section 5.4 of the debug plan [Ref1].
  If no single pair has "loss" and the sum does, several commits share the loss, and the report gives all
  estimates.
- **T-instr.** For the pair that T-commit names: the executed instructions and the cycles per decode step inside
  the kernel and in the wait for the slowest section, from 8 profiles per build.
- **T-code (hypothesis H4): the start address of the kernel changes, and the source stays.** This test is
  conditional. It needs two binaries of one source whose kernels start at 0 and at 48 modulo 64.
  - An alignment of the function cannot give the value 48. A way that is to be tried: the alignment 64 in both
    builds, and in one build 48 bytes of padding in front of the entry of the kernel. clang can emit such bytes
    for a function (its attribute for a patchable function entry).
  - Before any timing, four things are verified for the pair: the linked start addresses of the kernel (0 and 48
    modulo 64), equal instruction bytes of the kernel apart from the relocation fields, an equal TLS size, and
    equal sampled positions and array offsets.
  - If such a pair cannot be made, the test does not run, and hypothesis H4 stays open in the report.
  - If the pair passes the four checks, a pilot comparison in cell L tests it.
- **A lead, not a test:** our build against the nightly file of the same commit at the same sampled position.
  The two differ in the models that they hold, in the order of their code and in the place of their code.
- A fix for hypothesis H3 or H4 is a new change with its own tests. It needs jhan's decision (decision 5).

### S7. Intel check on delphi-3b35 (est. 2 hours)

- Level L3 with the recipe of the Intel test of 2026-11-27 [Ref23]: one Muse Glimmer engine with 8 users and
  prompt 1024, and one llama-3.1-8b engine on 4 cards with 32 users, prompt 4096 and CPU attention.
- First an exploring scan: build M at 8 glibc settings with AMX on, one run per cell and setting. It shows whether
  the Intel CPU has a position effect at all. Without it a difference between M and F cannot be read.
- Then counted passes with the arms M and F, with AMX on (check A11). A second pair with `TRON_AMX_DISABLE=1` is
  recorded.
- The load of delphi-3b35 is measured before every run and reported. Only our half of the cards is used.

### S8. Pull request

- Nothing is pushed, and no PR is opened, before jhan says so.
- The branch holds the change, the note and the unit test. The PR text follows the PR-description skill. It gives
  the tests of S3, S5 and S7 with their numbers. It says that the evidence comes from builds with two models, and
  that the nightly is the confirmation.
- Before the merge the legacy CMake workflow runs on the final commit. It is the only CI pipeline that builds the
  AMX code [Ref24].

### S9. After the merge: the confirmation

- The nightly watch reads the first two nights whose build holds the merge [Ref2]. Check A13 is read.
- If a series stays low: read the TLS size and the listing of the new nightly file, sample its position and its
  array addresses at level L2 on machine T, and run it against nightly file x there.

## 6. Acceptance

**Before the PR.** These checks use builds with two models. Their result is provisional for the nightly package,
which holds all models.

| # | Check | Read from | Passes when | If it does not pass |
|---|---|---|---|---|
| A1 | The session shows the nightly loss. | S5, x to y | "loss" in cell G | Cell G: S5 stops. The machine profile is compared with the one of 2026-11-28, and S5 runs once more on another day. Cell L: the report says that this session does not show the loss of llama-3.1-8b. Check A2 then carries the reproduction for that cell. |
| A2 | The base build has the loss at its slow setting. | S5, M-fast to M-slow | "loss" in cells G and L | The base build does not show the problem in that cell. Checks A3 and A4 of that cell are then no evidence for the fix, and the report says so. |
| A3 | The change removes the loss where the base build has it. | S5, M-slow to F-slow, and x to F-slow | M-slow to F-slow: the whole interval is above 0. x to F-slow: "no loss of the nightly size". Cells G and L. | Cell G: stop, report. Cell L: step S6. |
| A4 | The fixed build does not depend on the three settings. | S5, every pair of F-default, F-fast and F-slow | Every pair: "stable" in cells G, L and C | S3c runs with build F. Then stop, report. |
| A5 | The fixed build is at the level of the Nov 25 file. | S5, x to F-default | "no loss of the nightly size" in cells G and L, "stable" in cell C | Cell G: stop, report. Cell L: step S6. |
| A6 | The change costs nothing against its own base. | S5, M-default to F-default, and M-fast to F-fast | Both pairs: "no loss of the nightly size" in cells G and L, "stable" in cell C | No PR in any form for the kernel of that cell (decision 2). Cell L: step S6. |
| A7 | TTFT is not longer. | S5, M-default to F-default, cells G, L and C | The whole interval of the TTFT difference is below +1.0 % | The whole interval is above +1.0 %: stop, report. Else the second block runs. |
| A8 | The arrays lie where the source says. | S5 step 4 | The address check of section 3.2 gives "pass" for build F at both settings. "Not decided" is no pass: the run is repeated with a longer sampling time. | Stop. The listing is read. |
| A9 | The kernel holds no added fill, copy or stack slot access. | S4 check 1 | The listing check of section 3.2 passes | The added work is removed before S5. |
| A10 | Same tokens. | S4 check 3 (Intel), S5 step 2 (AMD) | Identical tokens in every pair of runs | Stop. |
| A11 | The Intel CPU keeps its speed. | S7, M to F, AMX on | "no loss of the nightly size" for both models, and the TTFT rule of A7 | The PR waits. The report goes to jhan. |
| A12 | Unit tests and CI. | S4, S8 | All pass. The legacy CMake run has its host tests on an Intel runner. | The failure is fixed first. |

**Which checks apply to which shape.** A changed shape is a shape whose kernel has the wrapper in build F. Cell G
belongs to the shape of Muse Glimmer. Cells L and C belong to the shape of llama-3.1-8b. In form 1 of decision 2
the shape of llama-3.1-8b is unchanged.

| Check | Cells of a changed shape | Cells of an unchanged shape |
|---|---|---|
| A1 | Applies to cell G. | Does not apply. |
| A2, A3, A4, A5 | Apply. | Do not apply. The kernel keeps its position effect, so the pairs of A4 can differ for a known reason. The report gives the recovery status of that model apart: the result of S1c and the state of S6. |
| A6 | Applies. | Applies at all three settings: build M to build F at the same setting. |
| A7 | Applies. | Applies. |
| A8 | Applies. | Replaced: the sampled stack position of the kernel is equal in builds M and F, at the default and at the slow setting (S5 step 4). |
| A9 | Applies. | Replaced: the listing shows an equal kernel in builds M and F (S4 check 1). |
| A10, A11, A12 | Apply. | Apply. |

**After the merge.**

| # | Check | Read from | Passes when | If it does not pass |
|---|---|---|---|---|
| A13 | The nightly confirms it. | S9 | Both series are inside their bands on the first two nights | The follow-up of S9. |

- **What the evidence covers.** Checks A3 to A6 are counted at up to three glibc settings per cell. Step S3c adds
  a scan of 16 settings with one pilot comparison. Other positions are covered by the construction (checks A8 and
  A9), and not by a run. Check A13 is the test with the nightly package.
- **Two separate questions.** Checks A3 and A5 ask whether the old speed is back. Check A6 asks whether the
  change is safe to merge: the fixed build must not be slower than its own base at the setting of the service.
  Nightly file y against build F in cell L is recorded as well. It is no check.
- **A check that is open after 8 passes** is not decided. No third block runs. The acceptance is then not
  complete, and the report gives the interval. jhan decides whether more passes run on another day, or whether the
  nightly is taken as the check.
- **The limit of +1.0 % for TTFT** is the band of the nightly watch for TTFT [Ref2]. The TTFT comparisons of
  nightly file x with nightly file y on 2026-11-28 had intervals of ±0.1 % to ±0.5 % [Ref8] [Ref9] [Ref16].
- Every report gives each interval and says whether it contains 0.

## 7. Risks and limits

| # | Risk | What shows it | What follows |
|---|---|---|---|
| 1 | Hypothesis H0 is wrong: the two arrays are not the cause in Muse Glimmer. | S3b, row 1 | The plan stops before any PR code. |
| 2 | Stack data outside the arrays counts too. | S3c | S3d, or a stop with a report. |
| 3 | llama-3.1-8b keeps a loss after the change. | A3, A5 | S6. Its cause can be outside this change (H3, H4). |
| 4 | The page-aligned frame fixes the other stack slots at a slower place, and llama-3.1-8b gets slower than its base build. | A6 | No PR that changes this kernel. Test T-frame. |
| 5 | The change moves the arrays of the AMX path on the Intel CPU, and its speed changes. | A11 | The PR waits. The report goes to jhan. |
| 6 | The compiler handles a stack object aligned to 4,096 bytes badly, or the wrapper adds work. | A9 | Option B. |
| 7 | The fast offset holds for the AMD EPYC 9654 only. | Not tested | A new CPU model needs a new scan. The note in the source says how. |
| 8 | Another user starts work on the shared machine. | The load record of every run | The run is refused and run later. The report counts the refused runs. |
| 9 | The nightly package behaves differently from our builds with two models. | A13 | The follow-up of S9. |
| 10 | sw-dev-01 cannot make a build that equals our build Y, or its binaries do not run on the test machines. | S0 item 6 | The implementer stops and asks jhan (decision 6). |

Limits of the test design:

- Our builds hold two models, and the nightly build holds all. In cell G our builds do not show the loss at their
  default setting. So the plan tests the base build at its slow setting (check A2), and it calls the evidence
  before the merge provisional.
- A build with all models before the merge would close this gap. Its build time was never measured. It is
  decision 7.
- Level L2 is not the nightly. The prompts, the number of rounds, the missing platform service and the huge pages
  per card differ [Ref22].
- The intervals are not corrected for the number of comparisons in a session [Ref1].

## 8. Decisions needed from jhan

1. **Scope of the PR.** My recommendation: the wrapper for the two arrays alone (option A). The constant stack
   start (option C) is added only if step S3d needs it.
2. **One PR or two.** Every form of the PR needs check A6: the fixed build is not slower than its own base at
   the default setting and at the fast setting. A PR for Muse Glimmer alone has two forms. Form 1: the wrapper
   applies to kv_mul 16 only. Then llama-3.1-8b is an unchanged shape, and the right column of the table "Which
   checks apply to which shape" in section 6 holds for it: an equal kernel in the listings of builds M and F, an
   equal sampled position of that kernel in both builds, check A6 at all three settings, and the checks A7 and
   A10 to A12. The recovery of llama-3.1-8b is then no claim of the PR. Form 2: the wrapper applies to all
   shapes, and all checks pass for cells L and C. My recommendation: form 2 if these checks pass, else form 1 for
   Muse Glimmer now and step S6 for llama-3.1-8b.
3. **A test on the nightly machine before the merge.** My recommendation: no. The first nightly after the merge
   is the confirmation (check A13).
4. **A stopgap until the merge.** The glibc setting in the service environment would bring Muse Glimmer back for
   one given file. My recommendation: no, because the value is wrong again after any build that changes a size.
5. **A new change for hypothesis H3 or H4**, if step S6 names one.
6. **The build machine.** The plan builds on sw-dev-01, as jhan's written instruction for tron builds says
   [Ref27]. The earlier builds of this work were made on delphi-3b35, and the instruction file of the Claude
   agents has no rule for the build machine. If step S0 finds that sw-dev-01 cannot give an equal build, jhan
   chooses: builds on delphi-3b35 as an exception for this work, or a repair of the tool chain on sw-dev-01.
7. **A build with all models before the merge.** It would test the nightly configuration itself. Insufficient
   data on its cost: the build time was never measured. My recommendation: decide after step S5, when the size of
   the open risk is known.

## 9. Files

| What | Where |
|---|---|
| Debug plan (reviewed, not to be edited) | `muse-glimmer/status/debug-amd-regression.md` |
| Scripts, queues and README of the tests of 2026-11-28 | `intel-AMX/exec/amd-regress-20261127/` |
| Results per machine | `intel-AMX/exec/results/amd-regress-20261127/<host>/` |
| Result page | `intel-AMX/exec/results/amd-regress-20261127/report.html` |
| Nightly packages and our builds, unpacked | `~/workspace/ai-runs/amd-regress-20261127-debs/unpacked/` |
| Build trees on delphi-3b35 | `/var/tmp/jhan/b35-amxoff-{x,a,b,y,p,r}` |
| tron repository | `~/workspace/tron` (its local copy of main is older than commit y, fetch first) |
| Desk tools of this plan | `intel-AMX/exec/amd-fix-20261128/`: `kernel-listing.py` (the listing facts of sections 2.4 and 2.8), `array-address-check.py` (the array addresses from memory samples) and `check-plan-numbers.py` (recomputes the numbers of this plan from the stored results) |
| New work of this plan | the same folder, with a README that the implementer extends |

## References

- [Ref1] `muse-glimmer/status/debug-amd-regression.md`: the reviewed debug plan. Section 4.1 holds the roles of
  the machines, section 4.5 the rules, section 4.6 the cells, section 4.7 the decision rule, section 5.4 the
  search for a commit.
- [Ref2] `muse-glimmer/pr5022-nightly-watch/` (`watch.py`, `README.md`, `status.json`): the nightly values, read
  from the Talos service, with the normal value and the band of every series.
- [Ref3] tron at `d78690dbf6`, `src/tron/kernels/amx_attn.cpp:195-198`: the thread-local table `P` (16 × 64 values
  of 2 bytes) and the comment that a function template has one such table per instance.
- [Ref4] `intel-AMX/exec/amd-regress-20261127/tls-test-summary.py`, table `TLS`: the TLS sizes, read with
  `readelf -lW` from the files.
- [Ref5] `intel-AMX/exec/pr5022-amxoff-ab-20261126/attn-objcmp.sh` and `attn-listing-equal.py`: sizes of the
  compiled attention function before and after PR 5022.
- [Ref6] `intel-AMX/exec/amd-fix-20261128/kernel-listing.py`, output in
  `intel-AMX/exec/results/amd-fix-20261128/kernel-listing.txt`. It runs `objdump` on the rinzler files of our builds
  X and Y (`~/workspace/ai-runs/amd-regress-20261127-debs/unpacked/b35build.*`) at the kernel addresses of
  `tls-test-summary.py`. The frame is the `sub rsp` value of the first lines. The arrays are the stack operands of
  the `vdpbf16ps` block.
- [Ref7] Result page of the debug work: `intel-AMX/exec/results/amd-regress-20261127/report.html`, also at
  https://claude.ai/artifact/NykLRDfZipC1tFbzj63J8y (private). Its section 8 holds the load of every machine.
- [Ref8] `intel-AMX/exec/results/amd-regress-20261127/andoria-07/analysis-L2-ea-look1.txt`.
- [Ref9] `intel-AMX/exec/results/amd-regress-20261127/andoria-11/analysis-L2-look2.txt`.
- [Ref10] `intel-AMX/exec/amd-regress-20261127/README.md`, sections "Machines" and "Findings before the counted
  passes".
- [Ref11] `intel-AMX/exec/results/amd-regress-20261127/andoria-07/l2/logs/attnstats-G-p57-58.json`, made by
  `attnstats-summary.py`.
- [Ref12] `intel-AMX/exec/results/amd-regress-20261127/andoria-07/l2/logs/tls-test-G.txt`, made by
  `tls-test-summary.py` from the runs of `queue-andoria-07j.sh`. The script holds the position formula.
- [Ref13] `intel-AMX/exec/results/amd-regress-20261127/andoria-11/l2/logs/tls-test-G.txt` and `tls-test-L.txt`.
- [Ref14] `intel-AMX/exec/amd-regress-20261127/README.md`, section "The nightly packages", and
  `results/amd-regress-20261127/packages/attention-function-in-packages.txt`.
- [Ref15] `intel-AMX/exec/results/amd-regress-20261127/andoria-07/l2/logs/tls-scan-G.txt`, from the runs of
  `queue-andoria-07k.sh` (32 runs in est. 30 minutes).
- [Ref16] `intel-AMX/exec/results/amd-regress-20261127/andoria-07/analysis-L2-fix.txt`.
- [Ref17] `intel-AMX/exec/results/amd-regress-20261127/andoria-11/l2/logs/tls-scan-L.txt`, from the runs of
  `queue-andoria-11d.sh` (one run every 96 s).
- [Ref18] `intel-AMX/exec/results/amd-regress-20261127/andoria-11/l2/logs/perf-compare-L-x-y.json`, made by
  `perf-compare.py` from the pilot passes 31 and 32.
- [Ref19] `intel-AMX/exec/results/amd-regress-20261127/andoria-07/l2/logs/perfmem-G-p8{1,2,3,4}*.json`, made by
  `perf-mem-summary.py`.
- [Ref20] tron at `d78690dbf6`, `h/tron/models/self_attention.hpp`: `apply_page_tok` at lines 1834 to 1978,
  `s_pages` at line 1897, `dot_q` at line 1911, the dot-product loop at lines 1917 to 1940.
- [Ref21] `intel-AMX/exec/amd-regress-20261127/build-rinzler-3b35.sh` and `build-inner-3b35.sh`, with the logs in
  `results/amd-regress-20261127/build-inner/`.
- [Ref22] `intel-AMX/exec/amd-regress-20261127/README.md`: the level L2 scripts (`l2-run.sh`, `l2-chain.sh`,
  `l2-load.py`), the hooks, `membw.sh`, `restore-hugepages.sh`, and the differences between level L2 and the
  nightly.
- [Ref23] `intel-AMX/exec/pr5022-amxoff-ab-20261126/README.md` and `intel-AMX/exec/pr5022-optb-20261124/README.md`:
  the runtron recipe on delphi-3b35 with its identity runs and its throughput chains.
- [Ref24] tron `README.ci.md`, section "CMake and CTest (`cmake-single-platform.yml`)".
- [Ref25] `intel-AMX/exec/amd-fix-20261128/array-address-check.py`, output in
  `intel-AMX/exec/results/amd-fix-20261128/array-address-check.txt`. It reads the memory samples of the pilot
  passes 81 to 84 on andoria-07 (`results/amd-regress-20261127/andoria-07/l2/logs/G__*__p8*.mem.gz`).
- [Ref26] jhan's messages of 2026-11-28 in the session that wrote this plan: the list of AMD machines for the
  debug work (06:05 UTC), and the request for this plan with a handoff that lists the same machines. The handoff
  file `muse-glimmer/status/fix-amd-regression-handoff.md` will quote them.
- [Ref27] `~/.codex/AGENTS.md`, section "dev build machine". The instruction file of the Claude agents
  (`~/.claude/CLAUDE.md`) has no such section.
