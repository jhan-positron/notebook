# PR 5666 root cause: plan to find why the place of one array changes the speed

Written 2026-11-30. State: a plan. No step of it has run, except the desk
analysis of stored samples that is listed under "What we know".

Updated 2026-11-30 23:25 UTC: the AMD test machine is now andoria-b1a3. The
new section "The AMD test machine: andoria-b1a3" holds its rules and its
state. The decisions at the end are changed to match.

Updated 2026-12-01 00:25 UTC: the section "For the agent that executes this
plan" is new. It comes first, because another agent will execute the plan.

## For the agent that executes this plan

**Updated 2026-12-01 02:16 UTC by the session that executes the plan.** Execution started on 2026-12-01 00:36 UTC on jhan's order in the chat. The record of every step is the state table of `~/workspace/intel-AMX/exec/amd-mech-20261130/README.md`. In short:

- Counter access on andoria-b1a3 is open since 2026-12-01 00:36 UTC (`kernel.perf_event_paranoid` is 1). The perf tool of that machine needs raw event codes. The run list of step 2 exists in that form.
- jhan answered two points in the chat: the stop of the nightly engines is allowed for this plan ("Yes, for this task"), and the first runs with cards start when the nightly test releases the lease. The decisions 2 to 4 at the end of this plan are not answered. andoria-07 still needs jhan to name it before step 5 uses it.
- Step 1 is done: `exec/results/amd-mech-20261130/step1-desk-model.md`. H1b and H2 are not supported by the stored samples and by the model. H1a and H1c come first.
- Step 3: the test program exists (`exec/amd-mech-20261130/kloop/`). With one thread it does not show the slow range (exploring runs of 2026-12-01). Runs with 71 threads and 1 GiB pages are prepared.
- Steps 2 and 5 on the machine: prepared, not run. The run scripts for andoria-b1a3 are in `exec/amd-mech-20261130/b1a3/`. The probe build with the prefetch request is built (`swdbuild.p-68cb84ce`).
- The lists below under "What is not ready for andoria-b1a3" describe the state before this work. They are solved by the folder `b1a3/`.

State on 2026-12-01 00:25 UTC (before the execution):

- No step has run. Step 1 and the writing part of step 3 need no machine.
- The request for counter access on andoria-b1a3 is with the owner of the
  nightly tests since 2026-11-30 16:05 PST. No answer has come, and the
  setting is still 4. Step 2 waits for it.
- jhan has not answered the four decisions at the end of this plan. Ask jhan
  before the first run window on andoria-b1a3, before any stop of the
  engines, and before anything is posted on the PR.

Read first, in this order:

1. This plan.
2. The rules of the machine: `~/.claude/CLAUDE.md`, section "andoria-b1a3",
   and the how-to `~/workspace/notebook/handoffs/andoria-b1a3.md`.
3. The record of this work:
   `~/workspace/intel-AMX/exec/amd-mech-20261130/README.md`. It holds the
   design of the prepared steps and the state table. Add a row to that table
   after every step. Results go to
   `~/workspace/intel-AMX/exec/results/amd-mech-20261130/`.
4. The record of the fix work:
   `~/workspace/intel-AMX/exec/amd-fix-20261128/README.md`, and the handoff
   `~/workspace/intel-AMX/muse-glimmer/status/fix-amd-regression-handoff.md`.
   They hold the build recipe (`build-swdev.sh`), the run scripts for a
   server under the nightly load, and the decision rule of step 5.

What is not ready for andoria-b1a3:

- The run scripts of the fix work (`l2-run.sh`, `l2-stop.sh` and the
  `queue-*.sh` files) take their machine settings from
  `settings-andoria-07.sh` and `settings-andoria-11.sh`. No settings file
  exists for andoria-b1a3.
- These scripts put back the huge page files of other accounts
  (`restore-hugepages.sh`), which andoria-b1a3 does not need. No script of
  the folder knows a stop time, and none stops the engines.
- No run of ours has happened on andoria-b1a3. The how-to lists what is not
  tested there.

The PR: tron draft PR 5666, head `31d665ab90`. Two replies name this work:
the answer on the cause [Ref13], and the reply of 2026-12-01 00:16 UTC on a
general design, whose work item A is this plan [Ref19]. The work items B, C
and D of that reply have no plan file.

## Short version

On the AMD CPU, the attention code of tron (the inference program under test)
is about 2 % slower when one of its work arrays starts 0 to 640 bytes after a
memory page boundary. One symptom inside the CPU is known (the stored key
vectors reach the first-level cache late), and the link from the array to that
symptom is not known. This plan looks for the link in six steps, with a small
stand-alone test program as the main tool.

## The question

jhan wrote on PR 5666 [Ref11], under the sentence "The mechanism inside the
CPU is not identified" [Ref1]:

> So, we are not clear why data section move would cause performance
> regression? If so, please investigate.

The answer today is yes: the cause is not clear. The reply on the PR says the
same and names this plan [Ref13]. The picture shows what is measured and
where the gap is.

```
 score array starts        ?           key vectors        layer is
 0..640 B after a   --> NOT KNOWN --> arrive late in --> 4.6 us slower
 page boundary                        the L1 cache
   (measured)                        (lead, samples)      (measured)
```

## Words used here

- **tron**: the inference program under test. **rinzler**: its production
  server.
- **Attention kernel**: the compiled function `apply_page_tok` of one model
  shape, in `h/tron/models/self_attention.hpp`. It computes attention on the
  CPU.
- **KV page**: a block of 64 stored tokens with their key and value vectors.
- **K row**: the key vector of one stored token. For Muse Glimmer 30B it has
  128 bf16 numbers (bf16 is a 16-bit number format). That is 256 bytes, or 4
  cache lines of 64 bytes.
- **kv_mul**: the number of query heads that share one key head: 16 for Muse
  Glimmer 30B, 4 for llama-3.1-8b.
- **`s_pages`**: the score array of the kernel, on the stack. It has one row
  of 64 scores per query head. Muse Glimmer: 16 rows, 4,096 bytes.
  llama-3.1-8b: 4 rows, 1,024 bytes.
- **`dot_q`**: the copy of the query vectors that the dot products read, on
  the stack (Muse Glimmer: 4,096 bytes).
- **Offset**: the start address of an array modulo 4,096. A memory page has
  4,096 bytes.
- **Layer time**: the time of one attention layer on the CPU, from tron's own
  timers (`TRON_ATTN_STATS=1`), in microseconds (us).
- **L1, L2, L3**: the three data caches of the CPU. L1 is the first-level
  cache of one core (32 KiB).
- **Hardware prefetcher**: a part of the CPU that loads data into a cache
  before the program reads it. The event list of this CPU names six of them
  [Ref8].
- **False dependence**: the CPU compares a read with earlier writes by the low
  12 bits of the address. When these bits are equal and the full addresses
  differ, the read waits for no reason.
- **Probe build**: a test build of tron, never merged. It reads the offsets of
  both arrays from the environment at start. One binary serves every offset.
- **Test program**: the stand-alone program of step 3. It runs the loop of the
  kernel without the server and without an FPGA card.
- **IBS samples**: records of single executed operations from the profiler
  `perf` on AMD CPUs. A record holds the data address and the cache level
  that served it.
- **Counter**: a register of the CPU that counts one kind of event, such as a
  fill of the L1 cache.
- **Exploring / controlled**: an exploring run gives leads and decides
  nothing. A controlled test has its rule fixed before it runs.
- **AMD test machine**: andoria-b1a3 (2 x AMD EPYC 9654), the machine of the
  nightly tests, since 2026-11-30. The stored results of this plan come from
  andoria-11 and andoria-07, which have the same CPU model. **Intel test
  machine**: delphi-3b35 (Intel Xeon 6962P).

## What we know

The loop of the Muse Glimmer kernel, for one stored token [Ref5]:

```
 16 passes, one per query head h = 0..15

 +----------------+    +----------------+    +------------------+
 | read dot_q[h]  | -> | read the K row | -> | write 1 score to |
 | 4 cache lines  |    | the same 4     |    | row h of s_pages |
 | (stack)        |    | cache lines    |    | (stack)          |
 +----------------+    +----------------+    +------------------+

 The 16 writes of one token lie 256 bytes apart.
```

Where the kernel is slow [Ref2]:

```
 offset of s_pages inside its memory page (Muse Glimmer, 8 users)

 0     640 768                 2304                    3840  4096
 +------+--+---------------------+-----------------------+----+
 | SLOW |  |                  fast                       |    |
 +------+--+---------------------+-----------------------+----+
 222.4 to 227.9 us      220.2 to 221.4 us                 next
 per layer              per layer                         page
                                 ^ PR 5666 puts the array here
```

| # | Fact | Kind | Source |
|---|---|---|---|
| 1 | `s_pages` at offset 512 against 2,304: the layer is 4.60 us slower (97.5 % interval 3.55 to 5.65 us). That is about 2 % of 221 us. | controlled | [Ref2] |
| 2 | `dot_q` at offset 512 against 2,304: +0.15 us (interval -0.91 to +1.20 us). Its place does not count. | controlled | [Ref2] |
| 3 | Slow offsets are 0 to 640. Offsets 768 to 3,840 are fast. The edge lies between 640 and 768. | exploring | [Ref2] |
| 4 | One binary gives both speeds. So the instructions are equal, and only data addresses differ. | by design | [Ref2] |
| 5 | At a slow offset 8.1 % and 8.9 % of the sampled K-row reads miss the L1 cache (two machines). At a fast offset it is 4.4 % and 4.3 %. | exploring | [Ref4] |
| 6 | The extra misses are served from memory or L3, not from L2. A line that L1 had pushed out would be found in L2. So these lines were not fetched in time. | exploring | [Ref4] |
| 7 | Writes to `s_pages`, reads of `dot_q` and the address translation change by 0.3 points or less. K lines that share an L1 set with a score line do not miss more often. | exploring | [Ref4] |
| 8 | llama-3.1-8b has another curve: 942 to 994 us over 32 offsets, with slow offsets at 0 to 128, 1,280 to 1,536 and 2,304 to 2,560. | exploring | [Ref6] |
| 9 | The Intel CPU shows no such effect for Muse Glimmer without AMX (AMX is the matrix instruction set of Intel CPUs): the decode rate spans 0.37 % over 8 stack positions that are 512 bytes apart. | exploring | [Ref7] |

Two limits that follow from facts 3 and 8:

- The llama-3.1-8b array has 1,024 bytes. At most of its slow offsets it lies
  inside one memory page. So "the array crosses a page boundary at a bad
  place" cannot be the whole cause.
- An explanation must give both curves: one slow range for 16 rows, and
  several slow ranges for 4 rows.

## When the root cause counts as found

All three must hold:

1. **Named.** One mechanism of the CPU, with the vendor text or the counter
   that defines it.
2. **Predicts.** From the list of reads and writes of the loop, it gives the
   slow offsets of both kernels (fact 3 and fact 8). It also says why the
   Intel CPU does not show the effect.
3. **Causes.** One change that the mechanism says must remove the effect
   removes it in a controlled test. One change that it says must not matter
   does not matter.

If the budget of this plan ends first, the result is the list of excluded
mechanisms, and the PR sentence stays "not identified".

## Hypotheses

None is shown. The column "It predicts" says what separates them.

| Name | Statement | It predicts | State |
|---|---|---|---|
| H1, late prefetch | The hardware prefetcher brings the K rows into L1 less well at the slow offsets. | Extra K-row misses from memory (seen, fact 5 and 6). A prefetch instruction for K rows in the code removes the effect. | Lead. The link to the array is open: H1a, H1b, H1c. |
| H1a, prefetch requests of the writes | The 16 score writes of a token form a pattern (256 bytes apart). A prefetcher follows it. Its requests take the place of K-row requests. | The slow range stays at the same offsets when the K data is shifted. Counters of one prefetcher differ. | Open. |
| H1b, late first read | A false dependence on a score write delays the first reads of a K row. The prefetcher follows the reads, so it starts late. | The slow range moves when the K data is shifted inside its page. | Open. |
| H1c, tracker capacity | The prefetcher follows a limited number of streams. The score lines push the K stream out. | The effect grows with the number of rows and shrinks when the writes go to one line. | Open. |
| H2, false dependence alone | Reads wait for writes with equal low 12 address bits. This costs time without a cache miss. | The effect stays when the K data comes from L1. The store conflict counter differs. | Open. Fact 5 is not explained by it. |
| H3, cache conflict | Score lines and K lines push each other out of L1. | Extra misses on K lines in the sets of score lines, served from L2. | Not supported (facts 6 and 7). |
| H4, address translation | More misses of the address translation table. | Translation misses differ. | Not supported (fact 7). |
| H5, writes | The score writes miss L1 or stall. | Write misses differ. | Not supported as the main effect (fact 7). |

## The steps

```
 Step 1  desk model, vendor texts      no machine
    |
    +--> Step 2  counters in rinzler   AMD test machine, est. 85 min
    |
    +--> Step 3  test program:         AMD test machine, est. 1 h
    |            show the slow range
    v
 Step 4  test program: switches        AMD test machine, est. 2 h
    |    that separate H1a, H1b,
    |    H1c and H2
    v
 Step 5  confirm in tron               build est. 10 min,
    |    (one probe build)             runs est. 1.5 h
    v
 Step 6  write the result              PR text, code note, brief
```

One part is optional and needs an admin: switching single prefetchers off
(step 4, row 8).

### Step 1: desk model and vendor texts (no machine)

- Write the list of reads and writes of one page visit, for both kernels,
  from the listings: every access with its address formula.
- For each hypothesis, compute one number per offset from that list. Example
  for H1b: the number of K-row reads that match a score write of the last 3
  passes in the low 12 address bits.
- Compare each number with the stored curves: Muse Glimmer (27 points),
  llama-3.1-8b (32 points) and the two nightly files of llama-3.1-8b (64
  points each) [Ref2] [Ref6].
- Split the stored samples of fact 5 by the place of the K row inside its
  memory page (16 places). H1b predicts that the extra misses follow the
  first K rows of a page.
- Check one piece of desk reasoning with the model. It is not measured. For
  the 16-row kernel, every offset that is a multiple of 256 gives the same
  number of such matches per token. The offset only decides which K rows
  they fall on. So H1b and H2 can depend on the offset only through the place
  of the K row inside its own memory page. Switch 2 of step 4 tests that.
- Read the vendor texts for this CPU family: the optimization guide (the
  prefetchers, the rules for a read after a write) and the processor
  reference (the register that switches single prefetchers, the event
  definitions) [Ref12].
- Output: the hypotheses in order, each with its predicted curve.
- Kind: exploring. It orders the work of steps 3 and 4. It removes nothing.

### Step 2: counters in rinzler (prepared, needs a go)

- What runs: the probe build under the nightly load (Muse Glimmer, 8 users),
  with both arrays at offset 512 and at 2,304. `perf stat` counts 4 events of
  the worker threads for 16 s in each run.
- Size: 12 event groups, 2 runs per group and side, 48 runs, est. 85 minutes
  [Ref8].
- Groups: L1 fills by source, prefetches by prefetcher, fill buffers, store
  conflicts, stalls by resource, requests to L2.
- Read-out: an event is a lead when every value of one side lies above every
  value of the other side. The tool is written and tested on made-up data
  [Ref8].
- Kind: exploring. A lead picks the switch of step 4 that runs first.
- These runs carry a measurement tool. Their decode rates are not results.

### Step 3: the test program shows the slow range

- Why: one point in rinzler takes about 80 s and 133 worker threads. The test
  program needs est. a few seconds per point, and it changes one thing at a
  time.
- What it is: one C++ file that includes tron's own `dotter` header and
  repeats the loop of the kernel: 16 passes per K row, one score write per
  pass. It needs no FPGA card and no server.
- Settings: the offset of `s_pages`, the offset of `dot_q`, the offset of the
  K data inside its page, the size of the K data (from L1 size to far above
  L3 size), the page size of the K data (4 KiB, 2 MiB, 1 GiB), the number of
  threads that run the same loop.
- Check before any use, fixed now: with K data from memory, the offsets 0 to
  640 are at least 1 % slower than 768 to 3,840, and two repeats of one point
  differ by less than 0.3 %. The 4-row variant shows more than one slow
  range.
- If one thread does not show it: add threads that load the memory, then the
  1 GiB pages of the server. If it still does not show: skip to step 5 and do
  the switches of step 4 as probe builds in rinzler. Each such switch costs
  est. 30 minutes of runs.
- The build and a functional test run on the build machine (no go needed).
  The measurement runs on the AMD test machine (needs a go).

### Step 4: switches that separate the hypotheses

Each row is one run of the test program over all offsets. "gone" means: the
slow range is no longer slower.

| # | Switch | H1a | H1b | H1c | H2 |
|---|---|---|---|---|---|
| 1 | K data small enough to stay in L1 | gone | gone | gone | stays |
| 2 | K data shifted by 256, 1,024 and 2,048 bytes inside its page | range stays | range moves | range stays | range moves |
| 3 | Prefetch instruction for the K row 4, 8 and 16 tokens ahead | gone | gone | gone | stays |
| 4 | All 16 scores of a token written to one cache line (64 bytes) | gone | changes | gone | changes |
| 5 | Rows of `s_pages` 320 bytes apart, not 256 | stays | changes | stays | changes |
| 6 | K row read once per token into registers, not 16 times | open | changes | open | changes |
| 7 | 4 rows, 8 rows and 16 rows with the same loop | changes | changes | grows with rows | changes |
| 8 | With an admin: each prefetcher switched off alone | gone for one prefetcher | gone for one | gone for one | stays |

- The cells are the predictions of the hypotheses as they are worded today.
  Step 1 checks each cell with the model before step 4 runs.
- Rule, fixed now: a switch result counts when the base run of the same
  session shows the slow range by the check of step 3.
- Counters run with each switch (the events of step 2 that were leads).
- Row 8 needs root. The account on the test machines has none. An admin would
  set the register for a window of est. 30 minutes and set it back.
- Outcome: one hypothesis whose column matches every row, or a new hypothesis
  from the rows that match none.

### Step 5: confirm in tron (one probe build, controlled)

- Build a probe build with the one switch that step 4 selected. For H1 this
  is the prefetch instruction for K rows. The source change for it is written
  and not compiled [Ref9].
- Controlled comparisons under the nightly load, with the rule of the fix
  work: 4 fresh pairs, 8 when open, limit 2.6 us for Muse Glimmer [Ref10].
  - Switch off, offset 512 against 2,304: expected "differs" (as fact 1).
  - Switch on, offset 512 against 2,304: the mechanism predicts "same".
  - Offset 2,304, switch on against off: shows what the switch itself costs.
- The same three comparisons for llama-3.1-8b, 32 users, at its slowest and
  fastest offset (limit 5.3 us).
- Repeat the Muse Glimmer comparisons on the second AMD machine, as the fix
  work did.

### Step 6: write the result

- The PR text: replace "The mechanism inside the CPU is not identified" by
  the mechanism and its proof, or by the list of excluded mechanisms.
- The note in the code (`Note [Placement of the attention work arrays]`): one
  paragraph on the cause.
- The two-page brief and the result page of the fix work.
- A decision for jhan: when the cause points to a change that removes the
  effect for both models (for example the prefetch instruction), it is a
  candidate to replace the placement. It would also cover llama-3.1-8b, which
  PR 5666 leaves open. Such a change needs the full tests on both CPUs.

## Cost and order

| Step | Machine | Time (est.) | Needs jhan's go |
|---|---|---|---|
| 1 desk model | agent machine | 3 h | no |
| 2 counters | AMD test machine | 85 min | yes |
| 3 test program, written and built | build machine | 3 h | no |
| 3 test program, measured | AMD test machine | 1 h | yes |
| 4 switches | AMD test machine | 2 h | yes |
| 4 row 8, prefetchers off | AMD test machine, admin | 30 min | yes, and an admin |
| 5 confirm in tron | build machine, AMD test machine | 2 h | yes |
| 6 write | agent machine | 1 h | reply on the PR: yes |

- Steps 1 and 3 (writing) need no machine. They start when jhan accepts this
  plan. Step 2 can run on the test machine in the same hours, once the jhan
  account can read counters there (open point 3 of the machine section).
- Stop rule: when step 4 ends with no hypothesis that matches, the work stops
  and reports the excluded list. Proposed budget: two working days.
- The work does not block PR 5666. The fix of the PR is measured without it.

## What is ready

- The desk analysis of stored samples (facts 5 to 7) [Ref3] [Ref4].
- The run list and the read-out tool of step 2 [Ref8].
- The source change of the prefetch probe of step 5, not compiled [Ref9].
- The probe build with both array offsets, built and staged on the shared
  file server [Ref2]. andoria-b1a3 sees the folder (checked 2026-11-30).
- The state reader for andoria-b1a3 [Ref15].

## The AMD test machine: andoria-b1a3 (added 2026-11-30)

The owner of the nightly tests offered andoria-b1a3 on 2026-11-30, and jhan
accepted [Ref14]. It is the machine that measured the nightly loss. It
replaces andoria-11 in this plan.

**One day on the machine:**

```
PST  19:05       03:45                      18:15   18:45  19:05
UTC  03:05       11:45                      02:15   02:45  03:05
      |  nightly  |        our window        |  off  | prep | nightly
      | lease busy|       lease absent       |       |      |
```

"Off" means that no process of ours runs.

- **Lease**: the file `/run/lock/systems-test-ci.lease`. Only the nightly
  test writes it. It is busy when the file exists, its `state` is `busy` and
  its expiry time lies in the future. The nightly test writes it again every
  60 s. It expires 15 minutes after the last write [Ref16].
- **Prep**: the root timer `nightly-prepare` at 02:45 UTC. It stops the
  engines (the two production servers `rinzler@0` and `rinzler@1`) and their
  control service. It ends every process named `runtron` or `rinzler`. It
  restores the engine configuration and deletes the unused huge page files.
  Then it starts the control service again [Ref16].
- The nightly test started between 03:05 and 03:07 UTC on the last 16 nights.
  It ended between 11:40 and 11:46 UTC on the last 11 nights, and between
  13:18 and 13:23 UTC on the 5 nights before. Its time limit is 16 hours
  [Ref15].

**Rules for our runs:**

1. We read the lease. We never write it. The prep step tests only the expiry
   time of the file, so a lease file of ours would make it skip its work.
   Such a file would also make the first step of the nightly test fail. This
   second point is my reading of the code and of the folder rights (the
   folder has the sticky bit, and the account of the nightly test cannot
   replace a file that jhan owns). It is not tested.
2. A run starts only when the lease is not busy, no other account runs a
   test, and the run ends before 02:15 UTC. The check repeats between runs.
3. Every process of ours has ended by 02:15 UTC (18:15 PST). The prep step
   ends only programs named `runtron` or `rinzler`. Another program of ours
   would run on into the nightly test. When such a program still holds a huge
   page file, the prep step refuses to start the services again, and the
   nightly test fails.
4. We change no setting that the prep step does not restore. Kernel settings
   and CPU registers are such settings. An exception needs a restore that
   runs by itself (decision 2).
5. The state reader records the lease, the engines, the load and the logins
   before every run window [Ref15].
6. Engines: as on delphi-3bda (the Intel machine of the nightly tests)
   [Ref17]. We stop them only when the lease is not busy and they are idle
   (no open session and no request in their log for 10 minutes). The stop
   goes through their control service (`POST /api/inference/down`). We do
   not start them again. The prep step brings the machine back for the
   nightly test.

**State read on 2026-11-30 23:24 UTC [Ref15]:**

| Item | Value | Meaning for the plan |
|---|---|---|
| Lease | absent | The nightly test does not hold the machine. |
| Engines | both up since 20:42 UTC, no session served since | They hold all 8 FPGA cards and all 280 huge pages. 157 of their threads spin, so the load average is 157. A run with cards needs them down. |
| Card access | the device files belong to the group `positron`, and jhan is a member | As on andoria-11. Not tested here. |
| Counter access | `kernel.perf_event_paranoid` is 4, and `perf stat` refuses the jhan account (tested) | Step 2 and every counter read of step 4 are blocked. andoria-11 has the value 1. |
| Kernel | 5.15.0-185, perf 5.15.200 | andoria-11 has kernel 6.8. The slowdown shows under both kernels: the nightly loss here, our runs there. |
| CPU | 2 x AMD EPYC 9654, microcode 0xa101148 | The CPU model of the stored results. |
| Logins | none | A test that another machine starts writes no lease and shows no login. |

**What changes in the steps:**

- Step 2 (counters) waits for counter access.
- Steps 3 and 4 measure time, so they run without counters. 22 cores of
  socket 0 and 21 cores of socket 1 carry no spinning engine thread (one
  sample) [Ref15]. The first runs of step 3 can use those cores while the
  engines stay up. If the repeat rule of step 3 (0.3 %) fails there, step 3
  needs the engines down.
- Step 5 needs the cards, so it needs the engines down.
- No huge page file must be restored by hand. The prep step deletes the
  files, and the engines make new ones.

**Points with the owner of the nightly tests** (state of 2026-11-30, after
jhan's review of my four questions):

1. Lease use and stop time: settled. It is the way we used delphi-3bda. No
   question goes to the owner.
2. Engines: settled. The owner wrote on 2026-09-15 for delphi-3bda: "Once
   that lease file is released then system CI is done. Then the system is
   yours to use, you can stop the rinzler instance with no worries about
   effecting system CI." [Ref17]. Rule 6 above is the recipe of that time.
3. Counter access: **open, the one request to the owner.** Set
   `kernel.perf_event_paranoid` on andoria-b1a3 from 4 to 1. No other
   machine changes. (andoria-07 and andoria-11 already have the value 1.)
   jhan sent the request on 2026-11-30 16:05 PST [Ref14]. A value set this
   way lasts until the next reboot of the machine.
4. Other users between two nightly tests: none (jhan, 2026-11-30).

**Effect of the counter setting on the nightly test: none, by the source.**

- Words: a program **creates** a counter with the system call
  `perf_event_open`. It names the event and the thread or CPU, and the
  kernel returns a handle. The program then **reads** the count through the
  handle. The kernel calls the creation "open".
- The kernel reads the setting only as a permission check at the creation
  of a counter. The read of a count has no check. Three side places also
  read the setting: the call that changes the attributes of an existing
  counter, the mapping of the sample buffer of a counter, and the read of
  the kernel symbol list (not active here, `kptr_restrict` is 1). The list
  of all readers in Linux 5.15 and in the Ubuntu addition is stored
  [Ref18]. No reader lies on a path that a program without counters runs.
- The nightly test creates counters in one place: `sudo turbostat`, for CPU
  frequency and power. Root passes the check at every value, so this command
  runs the same at 4 and at 1 [Ref18].
- The engine and its control service create no counter. The source of tron
  has no such code, and the two binaries name no counter interface [Ref18].
  So no service starts to count once the setting allows it.
- Not measured: no run of the nightly test at 4 against 1 exists.
- On delphi-3bda the value is 4 as well. There we set it to 0 with sudo for
  the minutes of a measurement and back to 4, so every nightly test ran at
  4 [Ref18]. The jhan account has no sudo on andoria-b1a3, so this way
  needs the owner each time.
- Our own counter runs end by 02:15 UTC with every other process of ours.

## Decisions for jhan

1. **Go for runs on andoria-b1a3** (steps 3, 4 and 5, and step 2 once
   counters can be read). Each run window starts on jhan's go in the chat.
   Each stop of the engines needs jhan's yes.
2. **Prefetchers off (step 4 row 8)**. It is the strongest single test for
   H1, and it needs root. The prep step does not restore CPU registers, so a
   forgotten switch would change the nightly numbers. Proposal: run it only
   with a root script that restores the registers by itself after a fixed
   time, or leave it out. The plan also works without it.
3. **Second machine for step 5**: andoria-07, as in the fix work.
4. **The budget**: two working days, with the stop rule above.

## Limits

- Facts 5 to 7 come from samples of 4 runs. They are leads.
- The test program has one thread and no server around it. Step 3 checks that
  it shows the effect before any conclusion is drawn from it.
- The vendor does not publish the full rules of the prefetchers. A cause can
  be shown by its effects (condition 3) even when the vendor text is silent.
- The result holds for this CPU model. Another AMD CPU model needs its own
  check.

## References

- [Ref1] PR comment of 2026-11-30 05:42 UTC:
  https://github.com/positron-ai/tron/pull/5666#issuecomment-7269929520
- [Ref2] `intel-AMX/exec/amd-fix-20261128/README.md`, table "State", rows
  "S3a, cell G" (2026-11-29 00:15) and "S3b, cell G" (01:56). Data:
  `exec/results/amd-fix-20261128/andoria-11/l2/logs/s3a-G-both.json`,
  `s3a-G-s.json`, `s3a-G-q.json`, `s3b-G-s.json`, `s3b-G-q.json`.
- [Ref3] `intel-AMX/exec/amd-mech-20261130/README.md`: the hypotheses, step D1
  (the desk analysis), step C1 (the counters) and step P1 (the prefetch
  probe).
- [Ref4] `intel-AMX/exec/results/amd-mech-20261130/d1-mem-leads.txt`, made by
  `exec/amd-mech-20261130/mem-leads.py` from the stored samples of the base
  build on andoria-11 and andoria-07.
- [Ref5] Listing of the kernel of the base build, offsets 0x19b0 to 0x1a68
  inside the function, printed with
  `exec/amd-fix-20261128/kernel-pair.py`.
- [Ref6] `exec/amd-fix-20261128/README.md`, rows "S3a, cell L" (2026-11-29
  01:22) and "S3a, cell L, lead" (01:32). Data:
  `exec/results/amd-fix-20261128/andoria-11/l2/logs/s3a-L-s.json`.
- [Ref7] `exec/amd-fix-20261128/README.md`, row "Addition to S7" (2026-11-28
  21:11).
- [Ref8] `exec/amd-mech-20261130/specs/c1.spec` (48 runs) and
  `counter-summary.py`. The event names in the list are those of the CPU:
  L1 stream, L1 stride, L1 region, L2 stream, L2 up/down, L2 next line.
- [Ref9] `exec/amd-mech-20261130/build-p.patch`, against the probe build
  (commit `311138e0c6`).
- [Ref10] `muse-glimmer/status/fix-amd-regression.md`, section 4.4 "Rules":
  the decision rule of the pilot comparisons and the limit T.
- [Ref11] PR 5666: https://github.com/positron-ai/tron/pull/5666
- [Ref12] AMD, "Software Optimization Guide for the AMD Zen4
  Microarchitecture", and AMD, "Processor Programming Reference for AMD
  Family 19h Model 11h". Not read yet. Step 1 reads them and records the
  document numbers and the sections used.
- [Ref13] Reply on the PR of 2026-11-30 18:03 UTC:
  https://github.com/positron-ai/tron/pull/5666#issuecomment-7287267187
- [Ref14] Slack direct message of the owner of the nightly tests (Rhys
  Jordan) to jhan, 2026-11-30 13:58 PST, with jhan's answer of 14:01 PST.
- [Ref15] `exec/results/amd-mech-20261130/andoria-b1a3-state-20261130.txt`,
  made by `exec/amd-mech-20261130/b1a3-state.sh`, and
  `nightly-runs-andoria-b1a3-20261130.txt` in the same folder (16 runs of the
  nightly workflow, read from GitHub).
- [Ref16] positron-ai/systems_test at commit `f154b4d`:
  `scripts/manage_dut_lease.py` (the lease) and
  `.github/workflows/system_ci_genoa96_rinzler.yaml` (the nightly workflow of
  this machine). The prep program is `/opt/positron/ci/nightly_prepare.py` on
  andoria-b1a3. A copy:
  `exec/results/amd-mech-20261130/andoria-b1a3-nightly_prepare.py.txt`.
- [Ref17] Slack direct message of the owner of the nightly tests to jhan,
  2026-09-15 11:22 PDT. The recipe: `intel-AMX/exec/lib-guard.sh`, functions
  `rinzler_takeover_if_idle` and `rinzler_stop_serving`.
- [Ref18] `exec/results/amd-mech-20261130/perf-paranoid-readers-linux-5.15.txt`
  (every reader of the setting in the kernel source) and
  `perf-paranoid-nightly-users-20261130.txt` in the same folder (which
  program of the nightly test opens counters, and the value on our other
  machines).
- [Ref19] Reply on the PR of 2026-12-01 00:16 UTC, written by another
  session:
  https://github.com/positron-ai/tron/pull/5666#issuecomment-7296135311
  Its record: `intel-AMX/exec/pr5666-general-20261130/README.md`.
